// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import org.json.JSONObject

class HelpFile(val path: String, val sha256: String, val title: String, val short: String, val summary: String, val updated: String, val sources: List<String>, val words: Int)
class HelpTopic(val id: String, val order: Int, val kind: String, val files: Map<String, HelpFile>)
class HelpSource(val id: String, val title: String, val url: String, val publisher: String, val date: String, val status: String)
class HelpIndex(val format: Int, val updated: String, val topics: List<HelpTopic>, val sources: List<HelpSource>)
class HelpEntry(val heading: String, val text: String)

/**
 * Reads the shared help data (shared/help/index.json and the texts it names; see shared/help/FORMAT.md). Every
 * file is checked against the SHA-256 in the index, so a reader never shows a text that does not match its index.
 */
class HelpRepository(private val src: TextSource) {
    fun index(): HelpIndex {
        val o = JSONObject(String(src.read("help/index.json"), Charsets.UTF_8))
        if (o.getInt("format") != 1) throw ParseError("unknown help format")
        fun <T> arr(a: org.json.JSONArray, f: (JSONObject) -> T) = (0 until a.length()).map { f(a.getJSONObject(it)) }
        val topics = arr(o.getJSONArray("topics")) { t ->
            val files = t.getJSONObject("files")
            HelpTopic(t.getString("id"), t.getInt("order"), t.getString("kind"), files.keyList().associateWith { lang ->
                val f = files.getJSONObject(lang)
                HelpFile(f.getString("path"), f.getString("sha256"), f.getString("title"), f.getString("short"), f.getString("summary"),
                    f.getString("updated"), f.getJSONArray("sources").let { a -> (0 until a.length()).map { a.getString(it) } }, f.getInt("words"))
            })
        }.sortedBy { it.order }
        val sources = arr(o.getJSONArray("sources")) { HelpSource(it.getString("id"), it.getString("title"), it.getString("url"), it.getString("publisher"), it.getString("date"), it.getString("status")) }
        return HelpIndex(o.getInt("format"), o.getString("updated"), topics, sources)
    }

    /** The body of one text (header removed), verified against the index. */
    fun body(topic: HelpTopic, lang: String): String {
        val f = topic.files[lang] ?: throw NoSuchElementException("no $lang text for ${topic.id}")
        val bytes = src.read("help/" + f.path)
        if (StixParser.sha256Hex(bytes) != f.sha256) throw ParseError("help text ${f.path} does not match the index")
        val s = String(bytes, Charsets.UTF_8)
        val m = Regex("^---\\n(.*?)\\n---\\n(.*)\\z", RegexOption.DOT_MATCHES_ALL).find(s) ?: throw ParseError("help text without header")
        return m.groupValues[2].trim()
    }

    /** For the glossary and the FAQ: one entry per "## " heading. */
    fun entries(body: String): List<HelpEntry> = Regex("(?m)^## ").split(body).map { it.trim() }.filter { it.isNotEmpty() }
        .map { it.substringBefore("\n").trim() to it.substringAfter("\n", "").trim() }.map { HelpEntry(it.first, it.second) }
}
