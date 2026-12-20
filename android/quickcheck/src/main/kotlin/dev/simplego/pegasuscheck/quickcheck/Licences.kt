// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import org.json.JSONObject

class ExclusionRule(val publisher: String, val reason: String, val reasonKey: String)

/**
 * Who published a list and under which licence, for the indicator-lists page: shared/lists/licences.json, the same
 * file the laptop reads, recorded in docs/SOURCES.md. A publisher with no stated licence is shown as "no licence
 * stated"; a publisher that is not in the table is shown as "not checked yet", never as licensed. Lists that name a
 * publisher whose repository states no licence are left out of the default set.
 */
class Licences private constructor(private val root: JSONObject) {
    private val publishers = root.getJSONObject("publishers")
    private val hosts = root.getJSONObject("hosts")
    val exclusions: List<ExclusionRule> = root.getJSONArray("excluded_by_default").let { a ->
        (0 until a.length()).map { a.getJSONObject(it).let { r -> ExclusionRule(r.getString("publisher"), r.getString("reason"), r.getString("reason_key")) } }
    }

    fun knownPublishers(): Set<String> = publishers.keyList().toSet()
    fun knownHosts(): Set<String> = hosts.keyList().toSet()
    fun checkedIndex(): List<Triple<String, String, List<String>>> = root.getJSONArray("index_checked").let { a ->
        (0 until a.length()).map { a.getJSONObject(it).let { e -> Triple(e.getString("name"), e.getString("host"), e.getJSONArray("sources").let { s -> (0 until s.length()).map { j -> s.getString(j) } }) } }
    }

    /** "Amnesty International, CC BY 2.0", "Meta, no licence stated", "X, not checked yet". */
    fun publisherLabel(name: String, t: Texts): String {
        val p = if (publishers.has(name)) publishers.getJSONObject(name) else return "$name, ${t["licence.unchecked"]}"
        return p.getString("display") + ", " + (if (p.isNull("licence")) t["licence.none"] else p.getString("licence"))
    }

    fun hostOf(url: String): String = Regex("^https://raw\\.githubusercontent\\.com/([^/]+)/([^/]+)/").find(url)?.let { "${it.groupValues[1]}/${it.groupValues[2]}" } ?: ""

    fun hostedUnder(url: String, t: Texts): String {
        val host = hostOf(url)
        return "${host.ifEmpty { "?" }}, " + (if (hosts.has(host)) hosts.getJSONObject(host).getString("licence") else t["licence.unchecked"])
    }

    /** Items whose publisher or host is not in the table: they show "not checked yet". */
    fun uncheckedItems(items: List<ManifestItem>): List<ManifestItem> =
        items.filter { i -> i.sources.any { !publishers.has(it) } || !hosts.has(hostOf(i.url)) }

    /** True when any list shows "not checked yet": the page then asks the user to update the App. */
    fun hasUnchecked(items: List<ManifestItem>): Boolean = uncheckedItems(items).isNotEmpty()

    fun exclusionFor(sources: List<String>): ExclusionRule? = exclusions.firstOrNull { it.publisher in sources }

    companion object {
        fun load(src: TextSource) = Licences(JSONObject(String(src.read("lists/licences.json"), Charsets.UTF_8)))
    }
}
