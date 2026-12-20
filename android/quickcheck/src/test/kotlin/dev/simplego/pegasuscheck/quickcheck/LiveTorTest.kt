// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import kotlin.test.*

/**
 * The public lists over a real Tor. Runs only when PEGASUS_CHECK_TOR_SOCKS=host:port is set (Orbot on a phone,
 * a Tor on the PC); otherwise it is reported as skipped. Nothing about a phone is involved: the snapshot is synthetic and
 * the one "planted" app id is taken from a real public list.
 */
class LiveTorTest {
    private val socks = System.getenv("PEGASUS_CHECK_TOR_SOCKS").orEmpty()

    @Test fun realListsOverTorAndAPlantedPublicAppId() {
        // reported as SKIPPED, not as passed, when there is no Tor (JUnit assumption)
        org.junit.jupiter.api.Assumptions.assumeTrue(socks.isNotEmpty(), "PEGASUS_CHECK_TOR_SOCKS is not set: no Tor available")
        val fetcher = TorFetcher(socks.substringBefore(":"), socks.substringAfter(":").toInt())
        val store = ListStore(TestData.tmp(), TestData.licences)
        val m = store.update(fetcher, { fetcher.isTor() })
        println("LIVE lists=${m.items.size} entries=${m.items.sumOf { it.entries }} newest=${m.newestEntry()} fetched=${m.fetchedAt.take(10)}")
        assertTrue(m.items.size >= 10); assertEquals("tor", m.via)
        val lists = store.load()
        val sha256 = lists.flatMap { it.second.fileHashes }.filter { it.length == 64 }.toSet()
        println("LIVE numbers: lists=${lists.size} entries=${m.items.sumOf { it.entries }} fileHashesSha256=${sha256.size} certHashes=${lists.flatMap { it.second.certHashes }.toSet().size} appIds=${lists.flatMap { it.second.appIds }.toSet().size} excluded=${m.excluded.size} unchecked=${TestData.licences.uncheckedItems(m.items).size}")
        val (item, list) = lists.first { it.second.appIds.isNotEmpty() }
        val planted = list.appIds.first()
        val certList = lists.firstOrNull { it.second.certHashes.isNotEmpty() }
        println("LIVE planted app id from \"${item.name}\" (${list.appIds.size} app ids in that list); cert-hash lists: ${lists.count { it.second.certHashes.isNotEmpty() }}")
        val hit = QuickCheck(store).run("live1", TestData.consent("live1")) { TestData.benign.copy(apps = TestData.benign.apps + AppInfo(planted)) }
        assertEquals(Verdict.SUSPICIOUS_ENTRY, hit.verdict)
        assertTrue(hit.findings.any { it.value == planted && it.listName == item.name })
        val miss = QuickCheck(store).run("live2", TestData.consent("live2")) { TestData.benign }
        assertEquals(Verdict.NOTHING_SUSPICIOUS, miss.verdict)
        val fileList = lists.firstOrNull { it.second.fileHashes.isNotEmpty() }
        if (fileList != null) {
            val h = fileList.second.fileHashes.first()
            val apk = if (h.length == 64) AppInfo("invalid.example.x", apkSha256 = listOf(h)) else if (h.length == 40) AppInfo("invalid.example.x", apkSha1 = listOf(h)) else AppInfo("invalid.example.x", apkMd5 = listOf(h))
            val viaApk = QuickCheck(store).run("live4", TestData.consent("live4")) { TestData.benign.copy(apps = listOf(apk)) }
            assertEquals(Category.APK, viaApk.findings.first().category)
            println("LIVE file-hash lists: ${lists.count { it.second.fileHashes.isNotEmpty() }} of ${lists.size}; hashes: ${lists.sumOf { it.second.fileHashes.size }} (sha256 ${lists.count { it.second.hasSha256 }} lists, sha1 ${lists.count { it.second.hasSha1 }}, md5 ${lists.count { it.second.hasMd5 }}), from \"${fileList.first.name}\"")
        }
        if (certList != null) {
            val h = certList.second.certHashes.first()
            val viaCert = QuickCheck(store).run("live3", TestData.consent("live3")) { TestData.benign.copy(apps = listOf(AppInfo("invalid.example.x", certSha256 = listOf(h)))) }
            assertEquals(Category.CERT, viaCert.findings.first().category)
        }
    }
}
