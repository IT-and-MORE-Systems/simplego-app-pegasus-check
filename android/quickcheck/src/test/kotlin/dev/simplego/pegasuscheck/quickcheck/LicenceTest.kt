// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import kotlin.test.*

/** Attribution on the indicator-lists page, and the lists that are left out of the default set. */
class LicenceTest {
    private val en = Texts(TestData.source, "en")
    private val de = Texts(TestData.source, "de")
    private val lic = TestData.licences

    @Test fun everyPublisherAndHostOfTheCheckedIndexIsInTheTable() {
        val idx = lic.checkedIndex()
        assertEquals(20, idx.size)
        assertTrue(idx.flatMap { it.third }.toSet().all { it in lic.knownPublishers() })
        assertTrue(idx.map { it.second }.toSet().all { it in lic.knownHosts() })
    }

    @Test fun thePageShowsPublisherAndLicenceAndSaysWhenThereIsNone() {
        assertEquals("Amnesty International, CC BY 2.0", lic.publisherLabel("Amnesty International", en))
        assertEquals("Cisco Talos, CC0", lic.publisherLabel("Cisco", en))
        assertEquals("ECHAP, CC BY 4.0", lic.publisherLabel("ECHAP", de))
        assertEquals("Meta, no licence stated", lic.publisherLabel("Meta", en))
        assertEquals("Meta, keine Lizenz angegeben", lic.publisherLabel("Meta", de))
        assertEquals("Zimperium, no licence stated", lic.publisherLabel("Zimperium", en))
        assertEquals("Some New Lab, not checked yet", lic.publisherLabel("Some New Lab", en))      // never shown as licensed
        assertEquals("mvt-project/mvt-indicators, MIT", lic.hostedUnder("https://raw.githubusercontent.com/mvt-project/mvt-indicators/main/x/y.stix2", en))
        assertEquals("example/other, not checked yet", lic.hostedUnder("https://raw.githubusercontent.com/example/other/main/x.stix2", en))
    }

    private fun fetcherWithZimperiumList(): TestData.FakeFetcher {
        val base = TestData.fakeLists().files.toMutableMap()
        val idx = TestData.indexYaml("Normal list") + "  -\n    type: github\n    name: BTMOB like list\n    sources:\n      - ESET\n      - Zimperium\n    references:\n      - https://example.invalid/r\n" +
            "    github:\n      owner: example-org\n      repo: example-repo\n      branch: main\n      path: lists/btmob.stix2\n"
        base[ListStore.INDEX_URL] = idx.toByteArray()
        base["https://raw.githubusercontent.com/example-org/example-repo/main/lists/btmob.stix2"] = TestData.stix("[app:id='invalid.example.btmob']")
        return TestData.FakeFetcher(base)
    }

    @Test fun aListNamingAPublisherWithoutLicenceIsNotInTheDefaultSet() {
        val f = fetcherWithZimperiumList(); val dir = TestData.tmp()
        val m = ListStore(dir, lic).update(f, { true })
        assertEquals(listOf("Normal list"), m.items.map { it.name })
        val ex = m.excluded.single()
        assertEquals("BTMOB like list", ex.name); assertEquals("Zimperium", ex.publisher); assertTrue("no licence" in ex.reason)
        assertTrue(f.calls.none { it.endsWith("btmob.stix2") }, "an excluded list is not even downloaded")
        assertEquals(1, java.io.File(dir, "files").listFiles()!!.size)
        assertEquals(1, Manifest.fromJson(m.toJson()).excluded.size)
    }

    @Test fun aUserCanStillTakeAnExcludedListByName() {
        val m = ListStore(TestData.tmp(), lic).update(fetcherWithZimperiumList(), { true }, include = setOf("BTMOB like list"))
        assertEquals(setOf("Normal list", "BTMOB like list"), m.items.map { it.name }.toSet()); assertTrue(m.excluded.isEmpty())
    }

    @Test fun theTextsForThePageExistInBothLanguages() {
        for (t in listOf(en, de)) for (k in listOf("licence.none", "licence.unchecked", "licence.hosted_under", "licence.excluded_title", "licence.excluded_line", "licence.col_publishers", "licence.reason_no_licence"))
            assertTrue(t[k].isNotBlank(), k)
        assertEquals(listOf("Zimperium"), lic.exclusions.map { it.publisher })
    }

    private fun item(name: String, sources: List<String>, host: String = "mvt-project/mvt-indicators") =
        ManifestItem(name, sources, "https://raw.githubusercontent.com/$host/main/x.stix2", "00", 1, "2026-12-01", "2026-12-20T00:00:00Z")

    @Test fun noNoticeWhenEveryListIsInTheTable() {
        val items = lic.checkedIndex().map { item(it.first, it.third, it.second) }
        assertFalse(lic.hasUnchecked(items)); assertTrue(lic.uncheckedItems(items).isEmpty())
    }

    @Test fun aNewPublisherOrANewHostMakesTheNoticeAppear() {
        val ok = item("Known", listOf("Meta")); val newPub = item("New", listOf("Some New Lab")); val newHost = item("Elsewhere", listOf("Meta"), "example-lab/new-iocs")
        assertTrue(lic.hasUnchecked(listOf(ok, newPub)))
        assertEquals(listOf("New", "Elsewhere"), lic.uncheckedItems(listOf(ok, newPub, newHost)).map { it.name })
        assertFalse(lic.hasUnchecked(listOf(ok)))
    }

    @Test fun theNoticeTextExistsInBothLanguages() {
        assertTrue("App" in en["licence.unchecked_notice"] && "App" in de["licence.unchecked_notice"])
        assertNotEquals(en["licence.unchecked_notice"], de["licence.unchecked_notice"])
    }
}
