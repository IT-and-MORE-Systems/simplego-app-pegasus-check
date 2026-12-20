// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.nio.file.Files

/** Synthetic data only. Package names use example.invalid; nothing here comes from a phone. */
object TestData {
    const val PLANTED_PKG = "invalid.example.planted.spy"
    const val PLANTED_CERT = "aabbccddeeff00112233445566778899aabbccddeeff00112233445566778899"
    const val PLANTED_APK = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"      // sha256 of a made-up APK
    const val PLANTED_APK_SHA1 = "fedcba9876543210fedcba9876543210fedcba98"
    const val PLANTED_CA = "00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff"

    val shared: File = File(System.getProperty("pegasuscheck.shared") ?: error("pegasuscheck.shared not set")).also { require(it.isDirectory) }
    val source = FileSource(shared)
    val licences: Licences = Licences.load(source)

    fun tmp(): File = Files.createTempDirectory("pegasus-test").toFile()

    fun stix(vararg patterns: String, modified: String = "2026-12-02T00:00:00.000Z"): ByteArray {
        val objs = JSONArray().put(JSONObject().put("type", "malware").put("id", "malware--1").put("name", "SYNTHETIC").put("modified", modified))
        patterns.forEachIndexed { i, p ->
            objs.put(JSONObject().put("type", "indicator").put("id", "indicator--$i").put("created", modified).put("modified", modified).put("pattern", p).put("pattern_type", "stix"))
        }
        return JSONObject().put("type", "bundle").put("id", "bundle--1").put("objects", objs).toString().toByteArray()
    }

    fun indexYaml(vararg names: String): String = buildString {
        append("indicators:\n")
        names.forEachIndexed { i, n ->
            append("  -\n    type: github\n    name: $n\n    sources:\n      - Synthetic Org\n    references:\n      - https://example.invalid/ref\n")
            append("    github:\n      owner: example-org\n      repo: example-repo\n      branch: main\n      path: lists/list$i.stix2\n")
        }
    }

    class FakeFetcher(val files: Map<String, ByteArray>) : Fetcher {
        val calls = ArrayList<String>()
        override fun fetch(url: String): ByteArray { calls += url; return files[url] ?: throw FetchError("no such file") }
    }

    fun fakeLists(): FakeFetcher = FakeFetcher(mapOf(
        ListStore.INDEX_URL to indexYaml("Synthetic list A", "Synthetic list B").toByteArray(),
        "https://raw.githubusercontent.com/example-org/example-repo/main/lists/list0.stix2" to stix("[app:id='$PLANTED_PKG']", "[app:cert.sha256='$PLANTED_CERT']"),
        "https://raw.githubusercontent.com/example-org/example-repo/main/lists/list1.stix2" to stix("[app:id='invalid.example.other']", "[domain-name:value='x.example.invalid']",
            "[file:hashes.'SHA-256'='${PLANTED_APK.uppercase()}']", "[file:hashes.sha1='$PLANTED_APK_SHA1']", modified = "2026-11-05T00:00:00.000Z"),
    ))

    fun storeWithLists(dir: File = tmp()): ListStore = ListStore(dir, TestData.licences).also { it.update(fakeLists(), { true }) }

    val benign = DeviceSnapshot(
        apps = listOf(AppInfo("invalid.example.mail", certSha256 = listOf("11".repeat(32))), AppInfo("invalid.example.maps", isSystem = true)),
        deviceAdmins = listOf("invalid.example.mdm"), accessibility = listOf(ServiceRef("invalid.example.reader", "invalid.example.reader.Svc")),
        vpnApps = listOf(VpnApp("invalid.example.vpn")), userCaCerts = listOf(CaCert("22".repeat(32), "33".repeat(20), "Example Corporate CA")),
    )

    fun consent(id: String) = Consent.confirm(id, ConsentItems.ALL, ConfirmedBy.USER, personPresent = true)
}
