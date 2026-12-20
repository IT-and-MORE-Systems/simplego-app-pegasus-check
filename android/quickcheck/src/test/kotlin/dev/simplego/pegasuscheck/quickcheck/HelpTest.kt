// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import java.io.File
import kotlin.test.*

/** The Android reader of the shared help data reads the very files the laptop reads. */
class HelpTest {
    private val repo = HelpRepository(TestData.source)

    @Test fun indexListsTenTopicsInBothLanguagesWithDates() {
        val idx = repo.index()
        assertEquals(1, idx.format); assertEquals(10, idx.topics.size)
        assertEquals("2026-12-20", idx.updated)
        for (t in idx.topics) {
            assertEquals(setOf("en", "de"), t.files.keys)
            for (f in t.files.values) { assertTrue(Regex("\\d{4}-\\d{2}-\\d{2}").matches(f.updated)); assertTrue(f.words >= 150); assertTrue(f.sources.isNotEmpty()) }
        }
        assertEquals(listOf("glossary", "faq"), idx.topics.filter { it.kind != "article" }.map { it.id })
    }

    @Test fun everyTextMatchesItsHashAndEveryCitedSourceIsDefined() {
        val idx = repo.index(); val known = idx.sources.map { it.id }.toSet()
        assertEquals(27, idx.sources.size); assertTrue(idx.sources.any { it.status == "excerpt only" })
        for (t in idx.topics) for ((lang, f) in t.files) {
            assertTrue(repo.body(t, lang).length > 400)
            assertTrue(f.sources.all { it in known }, "${t.id} $lang")
        }
    }

    @Test fun aTextChangedAfterTheIndexWasMadeIsRefused() {
        val copy = TestData.tmp(); TestData.shared.resolve("help").copyRecursively(File(copy, "help"))
        val repo2 = HelpRepository(FileSource(copy))
        val topic = repo2.index().topics.first()
        File(copy, "help/" + topic.files.getValue("en").path).appendText("\nAn unreviewed sentence.")
        assertFailsWith<ParseError> { repo2.body(topic, "en") }
    }

    @Test fun glossaryAndFaqSplitIntoEntries() {
        val idx = repo.index()
        for (lang in listOf("en", "de")) {
            assertEquals(24, repo.entries(repo.body(idx.topics.first { it.id == "glossary" }, lang)).size)
            assertEquals(15, repo.entries(repo.body(idx.topics.first { it.id == "faq" }, lang)).size)
        }
    }

    @Test fun theRestartStatementsNameSourceAndDateOnAndroidToo() {
        val idx = repo.index(); val rx = Regex("restart|neustart|persist|surviv|überleb", RegexOption.IGNORE_CASE)
        val date = Regex("\\d{4}-\\d{2}-\\d{2}|\\d{2}\\.\\d{2}\\.\\d{4}"); val org = Regex("Citizen Lab|Amnesty|Reporters Without Borders|Reporter ohne Grenzen|RSF|CPJ")
        var n = 0
        for (t in idx.topics) for (lang in listOf("en", "de")) for (line in repo.body(t, lang).lines().filter { !it.startsWith("#") && rx.containsMatchIn(it) }) {
            n++; assertTrue(date.containsMatchIn(line) && org.containsMatchIn(line), line.take(80))
        }
        assertTrue(n >= 6)
    }

    @Test fun pathsOutsideTheSharedFolderAreRefused() { assertFailsWith<IllegalArgumentException> { TestData.source.read("../README.md") } }
}
