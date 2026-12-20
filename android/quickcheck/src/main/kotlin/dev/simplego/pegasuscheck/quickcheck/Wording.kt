// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import org.json.JSONObject
import java.io.File

/** Where the shared files come from: the repository's `shared/` folder on the PC, the app's assets on Android. */
fun interface TextSource {
    fun read(path: String): ByteArray
}

class FileSource(private val root: File) : TextSource {
    override fun read(path: String): ByteArray {
        val f = File(root, path).canonicalFile
        require(f.path.startsWith(root.canonicalPath)) { "path outside the shared folder" }
        return f.readBytes()
    }
}

/** UI texts of the quick check: shared/ui/mobile.<lang>.json plus shared/ui/common.<lang>.json. */
class Texts(src: TextSource, val lang: String) {
    private val table = HashMap<String, String>()

    init {
        for (name in listOf("mobile", "common")) {
            val o = JSONObject(String(src.read("ui/$name.$lang.json"), Charsets.UTF_8))
            for (k in o.keyList()) table[k] = o.getString(k)
        }
    }

    val keys: Set<String> get() = table.keys
    operator fun get(key: String): String = table[key] ?: throw NoSuchElementException(key)
    fun format(key: String, vararg args: Pair<String, Any>): String = args.fold(get(key)) { s, (k, v) -> s.replace("{$k}", v.toString()) }
}

class Rendered(
    val headline: String, val lead: String, val limit: String, val checkedLine: String, val listsLine: String, val staleLine: String?,
    val found: List<String>, val now: List<String>, val experts: List<String>,
) {
    fun allText(): List<String> = listOfNotNull(headline, lead, limit, checkedLine, listsLine, staleLine) + found + now + experts
}

object Wording {
    /** The words no result text may contain: shared/ui/wording-rules.json, the same list as on the laptop. */
    fun forbidden(src: TextSource, lang: String): List<String> =
        JSONObject(String(src.read("ui/wording-rules.json"), Charsets.UTF_8)).getJSONObject("forbidden").getJSONArray(lang).let { a -> (0 until a.length()).map { a.getString(it) } }

    fun forbiddenHits(text: String, words: List<String>): List<String> {
        val low = text.lowercase()
        return words.filter { Regex("(?<![a-zäöüß])" + Regex.escape(it) + "(?![a-zäöüß])").containsMatchIn(low) }
    }

    /**
     * Two headlines only. Both always carry the note that only the laptop check is thorough and that spyware on
     * the same phone could hide from an app on that phone.
     */
    fun render(r: QuickResult, t: Texts, ageDays: Int? = null): Rendered {
        val suspicious = r.verdict == Verdict.SUSPICIOUS_ENTRY
        val checked = t.format("m.res.checked", "apps" to r.counts.apps, "admins" to r.counts.admins, "accessibility" to r.counts.accessibility, "vpn" to r.counts.vpn, "ca" to r.counts.ca) +
            (if (r.counts.apksHashed > 0) " " + t.format("m.res.checked_apk", "n" to r.counts.apksHashed) else "")
        val lists = t.format("m.res.lists", "fetched" to r.fetchDate.ifEmpty { "?" }, "newest" to r.newestEntry.ifEmpty { "?" })
        val stale = if (r.listsStale && ageDays != null) t.format("m.res.lists_stale", "days" to ageDays) else null
        val cat = mapOf(Category.APP to "m.cat.app", Category.CERT to "m.cat.cert", Category.APK to "m.cat.apk", Category.ADMIN to "m.cat.admin",
            Category.ACCESSIBILITY to "m.cat.accessibility", Category.VPN to "m.cat.vpn", Category.CA to "m.cat.ca")
        return if (suspicious) Rendered(
            t["m.res_susp.headline"], t.format("m.res_susp.lead", "n" to r.findings.size), t["m.res.limit"], checked, lists, stale,
            r.findings.map { t.format("m.res_susp.found_line", "category" to t[cat.getValue(it.category)], "value" to it.value, "list" to it.listName) },
            (1..4).map { t["m.res_susp.now_$it"] },
            listOf(t["result_susp.help_amnesty"], t["result_susp.help_accessnow"], t["result_susp.help_rsf"]),
        ) else Rendered(t["m.res_none.headline"], t["m.res_none.lead"], t["m.res.limit"], checked, lists, stale, emptyList(), emptyList(), emptyList())
    }
}
