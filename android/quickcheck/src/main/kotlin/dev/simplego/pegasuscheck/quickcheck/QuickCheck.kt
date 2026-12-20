// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import org.json.JSONArray
import org.json.JSONObject
import java.time.Instant

enum class Verdict { NOTHING_SUSPICIOUS, SUSPICIOUS_ENTRY }
enum class Category { APP, CERT, APK, ADMIN, ACCESSIBILITY, VPN, CA }

class Finding(val category: Category, val subject: String, val value: String, val listName: String, val indicatorType: String)
class ListUse(val name: String, val sources: List<String>, val sha256: String, val fetchedAt: String, val newestEntry: String, val entries: Int)
data class Counts(val apps: Int, val admins: Int, val accessibility: Int, val vpn: Int, val ca: Int, val apksHashed: Int = 0)

/**
 * One quick-check result. It never holds the phone's app list: only what was counted, what matched and which
 * lists were used.
 */
class QuickResult(
    val checkId: String, val createdAt: String, val verdict: Verdict, val findings: List<Finding>,
    val counts: Counts, val lists: List<ListUse>, val listsStale: Boolean,
) {
    val fetchDate get() = lists.maxOfOrNull { it.fetchedAt.take(10) } ?: ""
    val newestEntry get() = lists.maxOfOrNull { it.newestEntry } ?: ""

    fun toJson(): String = JSONObject().put("schema", 1).put("check_id", checkId).put("created_at", createdAt)
        .put("verdict", verdict.name).put("lists_stale", listsStale)
        .put("counts", JSONObject().put("apps", counts.apps).put("admins", counts.admins).put("accessibility", counts.accessibility).put("vpn", counts.vpn).put("ca", counts.ca).put("apks_hashed", counts.apksHashed))
        .put("findings", JSONArray(findings.map { JSONObject().put("category", it.category.name).put("subject", it.subject).put("value", it.value).put("list", it.listName).put("type", it.indicatorType) }))
        .put("lists", JSONArray(lists.map { JSONObject().put("name", it.name).put("sources", JSONArray(it.sources)).put("sha256", it.sha256).put("fetched_at", it.fetchedAt).put("newest_entry", it.newestEntry).put("entries", it.entries) }))
        .toString()

    companion object {
        fun fromJson(s: String): QuickResult {
            val o = JSONObject(s)
            if (o.getInt("schema") != 1) throw ParseError("unknown result schema")
            val c = o.getJSONObject("counts")
            fun <T> arr(k: String, f: (JSONObject) -> T) = o.getJSONArray(k).let { a -> (0 until a.length()).map { f(a.getJSONObject(it)) } }
            return QuickResult(o.getString("check_id"), o.getString("created_at"), Verdict.valueOf(o.getString("verdict")),
                arr("findings") { Finding(Category.valueOf(it.getString("category")), it.getString("subject"), it.getString("value"), it.getString("list"), it.getString("type")) },
                Counts(c.getInt("apps"), c.getInt("admins"), c.getInt("accessibility"), c.getInt("vpn"), c.getInt("ca"), c.optInt("apks_hashed", 0)),
                arr("lists") { x -> ListUse(x.getString("name"), x.getJSONArray("sources").let { a -> (0 until a.length()).map { a.getString(it) } }, x.getString("sha256"), x.getString("fetched_at"), x.getString("newest_entry"), x.getInt("entries")) },
                o.getBoolean("lists_stale"))
        }
    }
}

/** Compares a snapshot with the stored public lists. */
class QuickCheck(private val lists: ListStore, private val clock: () -> Instant = { Instant.now() }) {

    /**
     * Consent first: the collector is not called, and nothing is read from the phone, unless [consent] is valid
     * for [checkId]. There is no other way to run a check.
     */
    fun run(checkId: String, consent: Consent?, collector: SnapshotCollector): QuickResult {
        if (consent == null || !consent.isValidFor(checkId)) throw ConsentRequired("the quick check needs the owner's consent for this check")
        val loaded = lists.load()
        if (loaded.isEmpty()) throw FetchError("there are no indicator lists yet: update them over Tor first")
        val manifest = lists.manifest()!!
        val plan = CollectPlan(loaded.any { it.second.hasSha256 }, loaded.any { it.second.hasSha1 }, loaded.any { it.second.hasMd5 })
        val snap = collector.collect(plan)
        val found = LinkedHashSet<String>(); val findings = ArrayList<Finding>()
        fun add(cat: Category, subject: String, value: String, list: String, type: String) {
            if (found.add("$cat|$subject|$value|$list")) findings += Finding(cat, subject, value, list, type)
        }
        for ((item, list) in loaded) {
            for (a in snap.apps) {
                if (a.packageName in list.appIds) add(Category.APP, a.packageName, a.packageName, item.name, "app:id")
                for (h in a.certSha256 + a.certSha1 + a.certMd5) if (h.lowercase() in list.certHashes) add(Category.CERT, a.packageName, h.lowercase(), item.name, "app:cert")
            }
            for (a in snap.apps) for (h in a.apkSha256 + a.apkSha1 + a.apkMd5) if (h.lowercase() in list.fileHashes) add(Category.APK, a.packageName, h.lowercase(), item.name, "file:hashes")
            for (p in snap.deviceAdmins) if (p in list.appIds) add(Category.ADMIN, p, p, item.name, "app:id")
            for (s in snap.accessibility) if (s.packageName in list.appIds) add(Category.ACCESSIBILITY, s.packageName, s.packageName, item.name, "app:id")
            for (v in snap.vpnApps) if (v.packageName in list.appIds) add(Category.VPN, v.packageName, v.packageName, item.name, "app:id")
            for (c in snap.userCaCerts) for (h in listOf(c.sha256, c.sha1)) if (h.lowercase() in list.certHashes) add(Category.CA, c.subject.ifEmpty { h }, h.lowercase(), item.name, "app:cert")
        }
        return QuickResult(
            checkId, clock().toString(), if (findings.isEmpty()) Verdict.NOTHING_SUSPICIOUS else Verdict.SUSPICIOUS_ENTRY, findings,
            Counts(snap.apps.size, snap.deviceAdmins.size, snap.accessibility.size, snap.vpnApps.size, snap.userCaCerts.size,
                snap.apps.count { it.apkSha256.isNotEmpty() || it.apkSha1.isNotEmpty() || it.apkMd5.isNotEmpty() }),
            manifest.items.map { ListUse(it.name, it.sources, it.sha256, it.fetchedAt, it.newestEntry, it.entries) }, manifest.isStale(),
        )
    }
}
