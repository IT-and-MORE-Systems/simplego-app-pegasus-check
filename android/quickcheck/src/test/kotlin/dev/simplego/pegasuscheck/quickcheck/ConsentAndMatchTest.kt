// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import kotlin.test.*
import dev.simplego.pegasuscheck.quickcheck.TestData.PLANTED_CA
import dev.simplego.pegasuscheck.quickcheck.TestData.PLANTED_CERT
import dev.simplego.pegasuscheck.quickcheck.TestData.PLANTED_PKG

class ConsentTest {
    private val user = ConfirmedBy.USER

    @Test fun thePersonWhoUsesThePhoneMustBePresent() { assertFailsWith<ConsentRequired> { Consent.confirm("c1", ConsentItems.ALL, user, personPresent = false) } }

    @Test fun everyItemIsNeeded() {
        for (missing in ConsentItems.ALL) {
            val e = assertFailsWith<ConsentRequired> { Consent.confirm("c1", ConsentItems.ALL - missing, user, personPresent = true) }
            assertTrue(missing in e.message!!)
        }
        assertTrue("data_owner" in ConsentItems.ALL)
    }

    @Test fun theOwnerOfTheDeviceAloneCannotAgree() {
        // a company phone: the company (device owner) says yes, the employee who uses it has not agreed
        val e = assertFailsWith<ConsentRequired> { Consent.confirm("c1", ConsentItems.ALL, ConfirmedBy.DEVICE_OWNER_ONLY, personPresent = true) }
        assertTrue("uses the phone" in e.message!!)
        val nothingRead = SnapshotCollector { error("must not be called") }
        assertFailsWith<ConsentRequired> { QuickCheck(TestData.storeWithLists()).run("c1", null, nothingRead) }
    }

    @Test fun consentBelongsToOneCheck() {
        val c = Consent.confirm("c1", ConsentItems.ALL, user, true)
        assertTrue(c.isValidFor("c1")); assertFalse(c.isValidFor("c2"))
    }

    @Test fun aConsentOfAnEarlierVersionIsNotValid() {
        val old = Consent("c1", ConsentItems.ALL.filter { it != "data_owner" }.toSet(), "1", "2026-12-19T00:00:00Z", ConfirmedBy.USER)
        assertFalse(old.isValidFor("c1"))
        val deviceOwnerRecord = Consent("c1", ConsentItems.ALL.toSet(), ConsentItems.VERSION, "2026-12-20T00:00:00Z", ConfirmedBy.DEVICE_OWNER_ONLY)
        assertFalse(deviceOwnerRecord.isValidFor("c1"))
        var called = 0
        assertFailsWith<ConsentRequired> { QuickCheck(TestData.storeWithLists()).run("c1", deviceOwnerRecord) { called++; TestData.benign } }
        assertEquals(0, called)
    }

    @Test fun nothingIsReadFromThePhoneWithoutConsent() {
        val store = TestData.storeWithLists()
        var called = 0
        val collector = SnapshotCollector { called++; TestData.benign }
        assertFailsWith<ConsentRequired> { QuickCheck(store).run("c1", null, collector) }
        assertFailsWith<ConsentRequired> { QuickCheck(store).run("c1", Consent.confirm("other", ConsentItems.ALL, ConfirmedBy.USER, true), collector) }
        assertEquals(0, called, "the collector must not run before consent")
        QuickCheck(store).run("c1", TestData.consent("c1"), collector)
        assertEquals(1, called)
    }

    @Test fun noListsNoCheck() {
        val empty = ListStore(TestData.tmp(), TestData.licences)
        var called = 0
        assertFailsWith<FetchError> { QuickCheck(empty).run("c1", TestData.consent("c1")) { called++; TestData.benign } }
        assertEquals(0, called)
    }
}

class MatchTest {
    private val check get() = QuickCheck(TestData.storeWithLists())

    @Test fun benignPhoneGivesNothingSuspicious() {
        val r = check.run("c1", TestData.consent("c1")) { TestData.benign }
        assertEquals(Verdict.NOTHING_SUSPICIOUS, r.verdict)
        assertTrue(r.findings.isEmpty())
        assertEquals(Counts(2, 1, 1, 1, 1, 0), r.counts)
        assertEquals("2026-12-02", r.lists.maxOf { it.newestEntry })
        assertEquals(2, r.lists.size)
    }

    @Test fun plantedAppIsReported() {
        val snap = TestData.benign.copy(apps = TestData.benign.apps + AppInfo(PLANTED_PKG))
        val r = check.run("c1", TestData.consent("c1")) { snap }
        assertEquals(Verdict.SUSPICIOUS_ENTRY, r.verdict)
        val f = r.findings.single()
        assertEquals(Category.APP, f.category); assertEquals(PLANTED_PKG, f.value); assertEquals("Synthetic list A", f.listName)
    }

    @Test fun plantedSigningCertificateIsReported() {
        val snap = TestData.benign.copy(apps = listOf(AppInfo("invalid.example.innocent-name", certSha256 = listOf(PLANTED_CERT.uppercase()))))
        val f = check.run("c1", TestData.consent("c1")) { snap }.findings.single()
        assertEquals(Category.CERT, f.category); assertEquals("invalid.example.innocent-name", f.subject); assertEquals(PLANTED_CERT, f.value)
    }

    @Test fun adminAccessibilityVpnAndCaAreChecked() {
        val snap = DeviceSnapshot(emptyList(), listOf(PLANTED_PKG), listOf(ServiceRef(PLANTED_PKG, "x.Svc")), listOf(VpnApp(PLANTED_PKG)), listOf(CaCert(PLANTED_CA, "00".repeat(20), "Planted CA")))
        // the CA hash is not in the lists above, so only the three app-id categories match here
        val r = check.run("c1", TestData.consent("c1")) { snap }
        assertEquals(setOf(Category.ADMIN, Category.ACCESSIBILITY, Category.VPN), r.findings.map { it.category }.toSet())
        val withCa = QuickCheck(ListStore(TestData.tmp(), TestData.licences).also {
            it.update(TestData.FakeFetcher(mapOf(ListStore.INDEX_URL to TestData.indexYaml("L").toByteArray(),
                "https://raw.githubusercontent.com/example-org/example-repo/main/lists/list0.stix2" to TestData.stix("[app:cert.sha256='$PLANTED_CA']"))), { true })
        }).run("c2", TestData.consent("c2")) { snap }
        assertEquals(listOf(Category.CA), withCa.findings.map { it.category })
    }

    @Test fun theSameMatchIsReportedOnce() {
        val snap = TestData.benign.copy(apps = listOf(AppInfo(PLANTED_PKG), AppInfo(PLANTED_PKG)))
        assertEquals(1, check.run("c1", TestData.consent("c1")) { snap }.findings.size)
    }

    @Test fun theResultDoesNotKeepTheAppList() {
        val snap = TestData.benign.copy(apps = listOf(AppInfo("invalid.example.private-app-name")))
        val json = check.run("c1", TestData.consent("c1")) { snap }.toJson()
        assertFalse("private-app-name" in json)
        assertFalse("Example Corporate CA" in json)
    }
}
