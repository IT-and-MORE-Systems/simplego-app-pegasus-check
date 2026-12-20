// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import java.io.File
import kotlin.test.*

class ResultStoreTest {
    private fun result(id: String, planted: Boolean = false): QuickResult {
        val snap = if (planted) TestData.benign.copy(apps = listOf(AppInfo(TestData.PLANTED_PKG))) else TestData.benign
        return QuickCheck(TestData.storeWithLists()).run(id, TestData.consent(id)) { snap }
    }

    @Test fun resultIsEncryptedOnDiskAndOpensWithItsKey() {
        val dir = TestData.tmp(); val s = ResultStore(dir, InMemoryKeys())
        val r = result("c1", planted = true); s.save(r)
        val raw = File(dir, "c1.result").readBytes()
        assertFalse(String(raw, Charsets.ISO_8859_1).contains(TestData.PLANTED_PKG))
        assertEquals(r.toJson(), s.open("c1").toJson())
    }

    @Test fun aResultMovedToAnotherCheckDoesNotOpen() {
        val dir = TestData.tmp(); val keys = InMemoryKeys(); val s = ResultStore(dir, keys)
        s.save(result("c1")); s.save(result("c2"))
        File(dir, "c1.result").copyTo(File(dir, "c2.result"), overwrite = true)
        assertFailsWith<ParseError> { s.open("c2") }
    }

    @Test fun deleteRemovesKeyAndFile() {
        val dir = TestData.tmp(); val keys = InMemoryKeys(); val s = ResultStore(dir, keys)
        s.save(result("c1")); s.save(result("c2"))
        assertEquals(1, s.delete("c1"))
        assertNull(keys.get("c1")); assertFalse(File(dir, "c1.result").exists())
        assertFailsWith<FetchError> { s.open("c1") }
        assertEquals(listOf("c2"), s.history().map { it.checkId })
        assertEquals(1, s.deleteAll())
        assertTrue(dir.listFiles()!!.isEmpty()); assertTrue(s.history().isEmpty())
        assertEquals(0, s.delete("c1"))
    }
}

class WordingTest {
    private fun result(planted: Boolean): QuickResult {
        val snap = if (planted) TestData.benign.copy(apps = listOf(AppInfo(TestData.PLANTED_PKG))) else TestData.benign
        return QuickCheck(TestData.storeWithLists()).run("c1", TestData.consent("c1")) { snap }
    }

    @Test fun bothLanguagesHaveTheSameKeys() {
        assertEquals(Texts(TestData.source, "en").keys, Texts(TestData.source, "de").keys)
        for (l in listOf("en", "de")) { val t = Texts(TestData.source, l); assertTrue(t.keys.all { t[it].isNotBlank() }) }
    }

    @Test fun nothingSuspiciousUsesTheHonestWordingAndTheLaptopNote() {
        for (lang in listOf("en", "de")) {
            val t = Texts(TestData.source, lang); val out = Wording.render(result(false), t)
            assertEquals(if (lang == "en") "Quick check: nothing suspicious found" else "Schnellprüfung: nichts Verdächtiges gefunden", out.headline)
            assertEquals(t["m.res.limit"], out.limit)
            assertTrue(out.found.isEmpty())
            assertTrue("2026-12-02" in out.listsLine && "2026-" in out.listsLine, "the date of the lists is shown")
        }
        val en = Wording.render(result(false), Texts(TestData.source, "en"))
        assertTrue("laptop" in en.limit && "could hide from an app on this phone" in en.limit)
    }

    @Test fun aMatchSaysSuspiciousEntryNamesTheExpertsAndKeepsTheLaptopNote() {
        for (lang in listOf("en", "de")) {
            val t = Texts(TestData.source, lang); val out = Wording.render(result(true), t)
            assertEquals(if (lang == "en") "Quick check: suspicious entry found" else "Schnellprüfung: verdächtiger Eintrag gefunden", out.headline)
            assertTrue(out.found.single().contains(TestData.PLANTED_PKG))
            assertEquals(t["m.res.limit"], out.limit)
            assertTrue(out.experts.any { "Amnesty" in it } && out.experts.any { "Access Now" in it })
            assertTrue(out.now[1].contains("Pegasus"), "advice: the full laptop check")
            assertEquals(4, out.now.size)
        }
    }

    @Test fun noResultTextUsesAForbiddenWord() {
        for (lang in listOf("en", "de")) {
            val t = Texts(TestData.source, lang); val words = Wording.forbidden(TestData.source, lang)
            assertTrue(words.size >= 8)
            for (planted in listOf(false, true)) for (s in Wording.render(result(planted), t).allText().filter { !it.contains(TestData.PLANTED_PKG) })
                assertEquals(emptyList(), Wording.forbiddenHits(s, words), s)
            for (k in t.keys.filter { it.startsWith("m.res") }) assertEquals(emptyList(), Wording.forbiddenHits(t[k], words), k)
        }
        assertEquals(listOf("clean"), Wording.forbiddenHits("Your phone is clean.", Wording.forbidden(TestData.source, "en")))
    }

    @Test fun staleListsAreCalledOut() {
        val store = ListStore(TestData.tmp(), TestData.licences).also { it.update(TestData.fakeLists(), { true }, java.time.Instant.parse("2026-10-01T00:00:00Z")) }
        val r = QuickCheck(store).run("c1", TestData.consent("c1")) { TestData.benign }
        assertTrue(r.listsStale)
        assertTrue("40" in Wording.render(r, Texts(TestData.source, "en"), ageDays = 40).staleLine!!)
    }
}
