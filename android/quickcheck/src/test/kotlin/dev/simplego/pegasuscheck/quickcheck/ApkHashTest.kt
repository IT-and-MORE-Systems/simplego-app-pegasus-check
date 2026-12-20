// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import kotlin.test.*

/** APK file hashes: compared where the lists provide them, and only then computed. */
class ApkHashTest {
    private fun check() = QuickCheck(TestData.storeWithLists())

    @Test fun bothSpellingsOfAHashKeyAreUnderstood() {
        val l = StixParser.parse(TestData.stix("[file:hashes.'SHA-256'='AA${"b".repeat(62)}']", "[file:hashes.sha256='${"c".repeat(64)}']",
            "[file:hashes.MD5='${"d".repeat(32)}']", "[app:cert.'SHA-1'='${"e".repeat(40)}']", "[domain-name:value='x.example.invalid']"), "x")
        assertEquals(setOf("aa" + "b".repeat(62), "c".repeat(64), "d".repeat(32)), l.fileHashes)
        assertEquals(setOf("e".repeat(40)), l.certHashes)
        assertTrue(l.hasSha256 && l.hasMd5 && !l.hasSha1)
    }

    @Test fun theCollectorIsAskedForExactlyTheAlgorithmsTheListsHold() {
        var plan: CollectPlan? = null
        check().run("c1", TestData.consent("c1")) { p -> plan = p; TestData.benign }
        assertEquals(CollectPlan(apkSha256 = true, apkSha1 = true, apkMd5 = false), plan)
    }

    @Test fun withoutAnyFileHashInTheListsNothingIsHashed() {
        val store = ListStore(TestData.tmp(), TestData.licences).also {
            it.update(TestData.FakeFetcher(mapOf(ListStore.INDEX_URL to TestData.indexYaml("L").toByteArray(),
                "https://raw.githubusercontent.com/example-org/example-repo/main/lists/list0.stix2" to TestData.stix("[app:id='invalid.example.a']"))), { true })
        }
        var plan: CollectPlan? = null
        QuickCheck(store).run("c1", TestData.consent("c1")) { p -> plan = p; TestData.benign }
        assertFalse(plan!!.hashesApks)
    }

    @Test fun aPlantedApkHashIsReportedEvenWhenThePackageNameIsHarmless() {
        val snap = TestData.benign.copy(apps = listOf(AppInfo("invalid.example.innocent-name", apkSha256 = listOf(TestData.PLANTED_APK))))
        val r = check().run("c1", TestData.consent("c1")) { snap }
        assertEquals(Verdict.SUSPICIOUS_ENTRY, r.verdict)
        val f = r.findings.single()
        assertEquals(Category.APK, f.category); assertEquals("invalid.example.innocent-name", f.subject); assertEquals(TestData.PLANTED_APK, f.value)
        assertEquals(1, r.counts.apksHashed)
    }

    @Test fun sha1HashesAndSplitApksAreComparedToo() {
        val snap = TestData.benign.copy(apps = listOf(AppInfo("invalid.example.split", apkSha256 = listOf("00".repeat(32), "11".repeat(32)), apkSha1 = listOf("22".repeat(20), TestData.PLANTED_APK_SHA1))))
        assertEquals(TestData.PLANTED_APK_SHA1, check().run("c1", TestData.consent("c1")) { snap }.findings.single().value)
    }

    @Test fun aHarmlessFileHashGivesNothingSuspicious() {
        val snap = TestData.benign.copy(apps = listOf(AppInfo("invalid.example.fine", apkSha256 = listOf("99".repeat(32)))))
        assertEquals(Verdict.NOTHING_SUSPICIOUS, check().run("c1", TestData.consent("c1")) { snap }.verdict)
    }

    @Test fun theResultSaysHowManyAppFilesWereCompared() {
        val snap = TestData.benign.copy(apps = listOf(AppInfo("invalid.example.fine", apkSha256 = listOf("99".repeat(32))), AppInfo("invalid.example.other-app")))
        val r = check().run("c1", TestData.consent("c1")) { snap }
        for (lang in listOf("en", "de")) {
            val out = Wording.render(r, Texts(TestData.source, lang))
            assertTrue("1" in out.checkedLine && out.checkedLine.length > Texts(TestData.source, lang).format("m.res.checked", "apps" to 2, "admins" to 1, "accessibility" to 1, "vpn" to 1, "ca" to 1).length)
        }
        assertFalse(r.toJson().contains("9999999999"), "no hash of a harmless file is kept")
        assertEquals(1, QuickResult.fromJson(r.toJson()).counts.apksHashed)
    }

    @Test fun theApkMatchIsNamedInTheResultText() {
        val snap = TestData.benign.copy(apps = listOf(AppInfo("invalid.example.x", apkSha256 = listOf(TestData.PLANTED_APK))))
        val out = Wording.render(check().run("c1", TestData.consent("c1")) { snap }, Texts(TestData.source, "en"))
        assertTrue(out.found.single().startsWith("App file (APK hash):"))
    }
}
