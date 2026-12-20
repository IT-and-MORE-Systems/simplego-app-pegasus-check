// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import java.io.File
import java.net.ServerSocket
import java.time.Instant
import java.time.LocalDate
import kotlin.concurrent.thread
import kotlin.test.*

class ListStoreTest {
    @Test fun updateRecordsSourceAndDates() {
        val dir = TestData.tmp()
        val m = ListStore(dir, TestData.licences).update(TestData.fakeLists(), { true }, Instant.parse("2026-12-19T08:30:00Z"))
        assertEquals("2026-12-19T08:30:00Z", m.fetchedAt); assertEquals("tor", m.via)
        val (a, b) = m.items
        assertEquals("Synthetic list A", a.name); assertEquals(listOf("Synthetic Org"), a.sources); assertEquals(2, a.entries)
        assertEquals("2026-12-02", a.newestEntry); assertEquals("2026-11-05", b.newestEntry); assertEquals("2026-12-02", m.newestEntry())
        assertTrue(a.url.startsWith("https://raw.githubusercontent.com/"))
        assertEquals(m.toJson(), Manifest.fromJson(m.toJson()).toJson())
        assertEquals(2, ListStore(dir, TestData.licences).load().size)
    }

    @Test fun staleListsAreRecognised() {
        val m = ListStore(TestData.tmp(), TestData.licences).update(TestData.fakeLists(), { true }, Instant.parse("2026-11-01T00:00:00Z"))
        assertTrue(m.isStale(LocalDate.parse("2026-12-19"))); assertEquals(48, m.ageDays(LocalDate.parse("2026-12-19")))
        assertFalse(m.isStale(LocalDate.parse("2026-11-10")))
    }

    @Test fun noTorNoDownloadAndOldListsStay() {
        val store = ListStore(TestData.tmp(), TestData.licences)
        val first = store.update(TestData.fakeLists(), { true })
        val f = TestData.fakeLists()
        assertFailsWith<TorUnavailable> { store.update(f, { false }) }
        assertTrue(f.calls.isEmpty(), "not even the index may be requested without Tor")
        assertEquals(first.toJson(), store.manifest()!!.toJson())
    }

    @Test fun aFileThatIsNotStixIsRefused() {
        val files = TestData.fakeLists().files.toMutableMap()
        files["https://raw.githubusercontent.com/example-org/example-repo/main/lists/list0.stix2"] = "<html>no</html>".toByteArray()
        val store = ListStore(TestData.tmp(), TestData.licences)
        assertFailsWith<ParseError> { store.update(TestData.FakeFetcher(files), { true }) }
        assertNull(store.manifest())
    }

    @Test fun aChangedStoredFileIsRefused() {
        val dir = TestData.tmp(); val store = TestData.storeWithLists(dir)
        File(dir, "files").listFiles()!!.forEach { f -> f.writeText(f.readText().replace("invalid.example", "changed.example")) }
        assertFailsWith<FetchError> { store.load() }
    }

    @Test fun theIndexParserFailsClosed() {
        assertEquals(2, MiniYaml.parseIndex(TestData.indexYaml("A", "B")).size)
        assertFailsWith<ParseError> { MiniYaml.parseIndex("something: else\n") }
        assertFailsWith<ParseError> { MiniYaml.parseIndex("indicators:\n  -\n    type: github\n    name: X\n    github:\n      owner: o\n") }
    }

    @Test fun fetcherOnlyTalksHttpsToTheKnownHosts() {
        val f = TorFetcher("127.0.0.1", 9)
        for (bad in listOf("http://raw.githubusercontent.com/x", "https://evil.example.org/x", "ftp://raw.githubusercontent.com/x"))
            assertFailsWith<FetchError> { f.fetch(bad) }
    }

    @Test fun noTorMeansFailureNotADirectConnection() {
        assertFailsWith<TorUnavailable> { TorFetcher("127.0.0.1", 9, timeoutMs = 3000).fetch("https://raw.githubusercontent.com/x/y/main/z") }
    }

    @Test fun socks5SendsTheNameNotAnAddress() {
        val srv = ServerSocket(0, 1, java.net.InetAddress.getByName("127.0.0.1"))
        var greeting = ByteArray(0); var request = ByteArray(0)
        val t = thread {
            srv.accept().use { c ->
                val i = c.getInputStream(); val o = c.getOutputStream()
                val g = i.readNBytes(2); greeting = g + i.readNBytes(g[1].toInt())
                o.write(byteArrayOf(5, 0)); o.flush()
                val head = i.readNBytes(5)
                val rest = i.readNBytes(head[4].toInt() + 2)
                request = head + rest
                o.write(byteArrayOf(5, 5, 0, 1, 0, 0, 0, 0, 0, 0)); o.flush()      // connection refused
            }
        }
        assertFailsWith<TorUnavailable> { TorFetcher("127.0.0.1", srv.localPort, timeoutMs = 5000).fetch("https://raw.githubusercontent.com/x/y/main/z") }
        t.join(); srv.close()
        assertEquals(5, greeting[0].toInt())
        assertTrue(0.toByte() in greeting.drop(2))                                   // offers "no authentication"
        assertEquals(3, request[3].toInt())                                          // ATYP 3 = domain name
        assertEquals("raw.githubusercontent.com", String(request, 5, request[4].toInt()))
    }
}
