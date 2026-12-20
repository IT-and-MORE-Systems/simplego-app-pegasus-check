// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneOffset
import java.time.temporal.ChronoUnit

class ManifestItem(
    val name: String, val sources: List<String>, val url: String, val sha256: String,
    val entries: Int, val newestEntry: String, val fetchedAt: String,
)

class ExcludedList(val name: String, val publisher: String, val reason: String)

class Manifest(val fetchedAt: String, val via: String, val items: List<ManifestItem>, val excluded: List<ExcludedList> = emptyList()) {
    fun newestEntry() = items.maxOfOrNull { it.newestEntry } ?: ""
    fun ageDays(today: LocalDate = LocalDate.now(ZoneOffset.UTC)) = ChronoUnit.DAYS.between(LocalDate.parse(fetchedAt.take(10)), today).toInt()
    fun isStale(today: LocalDate = LocalDate.now(ZoneOffset.UTC)) = ageDays(today) > STALE_AFTER_DAYS

    fun toJson(): String = JSONObject().put("v", 1).put("fetched_at", fetchedAt).put("via", via).put("excluded", JSONArray(excluded.map { JSONObject().put("name", it.name).put("publisher", it.publisher).put("reason", it.reason) })).put("items", JSONArray(items.map {
        JSONObject().put("name", it.name).put("sources", JSONArray(it.sources)).put("url", it.url).put("sha256", it.sha256)
            .put("entries", it.entries).put("newest_entry", it.newestEntry).put("fetched_at", it.fetchedAt)
    })).toString(2)

    companion object {
        const val STALE_AFTER_DAYS = 14
        fun fromJson(s: String): Manifest {
            val o = JSONObject(s); val a = o.getJSONArray("items")
            return Manifest(o.getString("fetched_at"), o.optString("via", "tor"), (0 until a.length()).map { i ->
                val e = a.getJSONObject(i)
                ManifestItem(e.getString("name"), e.getJSONArray("sources").let { x -> (0 until x.length()).map { x.getString(it) } }, e.getString("url"),
                    e.getString("sha256"), e.getInt("entries"), e.getString("newest_entry"), e.getString("fetched_at"))
            }, o.optJSONArray("excluded")?.let { x -> (0 until x.length()).map { i -> x.getJSONObject(i).let { ExcludedList(it.getString("name"), it.getString("publisher"), it.getString("reason")) } } } ?: emptyList())
        }
    }
}

/** Public lists on the phone, each under its SHA-256, with source and date. A changed file is refused. */
class ListStore(private val dir: File, private val licences: Licences) {
    private val files = File(dir, "files")
    private val manifestFile = File(dir, "manifest.json")

    fun manifest(): Manifest? = if (manifestFile.exists()) Manifest.fromJson(manifestFile.readText()) else null

    /**
     * Fetch the index and every listed file through [fetcher]; the old lists stay if anything fails. Lists that name a
     * publisher whose repository states no licence are left out (and not downloaded) unless named in [include].
     */
    fun update(fetcher: Fetcher, isTor: () -> Boolean, now: Instant = Instant.now(), include: Set<String> = emptySet()): Manifest {
        if (!isTor()) throw TorUnavailable("the connection does not go through Tor")
        val fetchedAt = now.truncatedTo(ChronoUnit.SECONDS).toString()
        val indexBytes = fetcher.fetch(INDEX_URL)
        val index = MiniYaml.parseIndex(String(indexBytes, Charsets.UTF_8))
        val items = ArrayList<ManifestItem>(); val bodies = HashMap<String, ByteArray>(); val excluded = ArrayList<ExcludedList>()
        for (e in index) {
            val rule = licences.exclusionFor(e.sources)
            if (rule != null && e.name !in include) { excluded += ExcludedList(e.name, rule.publisher, rule.reason); continue }
            val url = "https://raw.githubusercontent.com/${e.owner}/${e.repo}/${e.branch}/${e.path}"
            val body = fetcher.fetch(url)
            val parsed = StixParser.parse(body, e.name)
            val sha = StixParser.sha256Hex(body)
            bodies[sha] = body
            items += ManifestItem(e.name, e.sources, url, sha, parsed.entries, parsed.newestEntry, fetchedAt)
        }
        if (items.isEmpty()) throw FetchError("no indicator file could be fetched")
        files.mkdirs()
        for ((sha, body) in bodies) File(files, "$sha.stix2").let { if (!it.exists()) it.writeBytes(body) }
        val m = Manifest(fetchedAt, "tor", items, excluded)
        manifestFile.writeText(m.toJson())
        val keep = items.map { "${it.sha256}.stix2" }.toSet()
        files.listFiles()?.filter { it.name !in keep }?.forEach { it.delete() }
        return m
    }

    /** The stored lists, each checked against its hash. */
    fun load(): List<Pair<ManifestItem, IndicatorList>> {
        val m = manifest() ?: return emptyList()
        return m.items.map { item ->
            val f = File(files, item.sha256 + ".stix2")
            val bytes = if (f.exists()) f.readBytes() else throw FetchError("a stored indicator list is missing: update the lists")
            if (StixParser.sha256Hex(bytes) != item.sha256) throw FetchError("a stored indicator list was changed: update the lists")
            item to StixParser.parse(bytes, item.name)
        }
    }

    companion object {
        const val INDEX_URL = "https://raw.githubusercontent.com/mvt-project/mvt-indicators/main/indicators.yaml"
    }
}
