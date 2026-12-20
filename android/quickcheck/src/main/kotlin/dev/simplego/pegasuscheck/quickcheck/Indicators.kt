// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import org.json.JSONObject
import java.security.MessageDigest

/** The parts of a STIX2 list that the quick check can use: app ids and certificate hashes. */
class IndicatorList(
    val name: String,
    val appIds: Set<String>,
    val certHashes: Set<String>,
    val entries: Int,
    val newestEntry: String,
    /** `file:hashes.*` values (md5, sha1, sha256), lower case; the hash length tells the algorithm. */
    val fileHashes: Set<String> = emptySet(),
) {
    val hasSha256 get() = fileHashes.any { it.length == 64 }
    val hasSha1 get() = fileHashes.any { it.length == 40 }
    val hasMd5 get() = fileHashes.any { it.length == 32 }
}

object StixParser {

    /** @throws ParseError if the file is not a STIX2 bundle. */
    fun parse(json: ByteArray, fallbackName: String): IndicatorList {
        val doc = try { JSONObject(String(json, Charsets.UTF_8)) } catch (e: Exception) { throw ParseError("an indicator file is not valid JSON") }
        val objects = doc.optJSONArray("objects")
        if (doc.optString("type") != "bundle" || objects == null) throw ParseError("an indicator file is not a STIX2 bundle")
        val apps = HashSet<String>(); val certs = HashSet<String>(); val files = HashSet<String>()
        var entries = 0; var newest = ""
        for (i in 0 until objects.length()) {
            val o = objects.optJSONObject(i) ?: continue
            if (o.optString("type") != "indicator") continue
            entries++
            val modified = o.optString("modified", o.optString("created", "")).take(10)
            if (modified > newest) newest = modified
            val (key, value) = splitPattern(o.optString("pattern")) ?: continue
            when (key) {
                "app:id" -> apps += value
                "app:cert.md5", "app:cert.sha1", "app:cert.sha256" -> certs += value.lowercase()
                "file:hashes.md5", "file:hashes.sha1", "file:hashes.sha256" -> files += value.lowercase()
            }
        }
        return IndicatorList(fallbackName, apps, certs, entries, newest, files)
    }

    /**
     * `[file:hashes.'SHA-256'='abc']` and `[file:hashes.sha256='abc']` both become ("file:hashes.sha256", "abc"), as in MVT:
     * quotes and hyphens are removed from the algorithm name only. Only single comparisons are understood.
     */
    internal fun splitPattern(pattern: String): Pair<String, String>? {
        val body = pattern.trim().removePrefix("[").removeSuffix("]")
        val i = body.indexOf('=')
        if (i < 0) return null
        var key = body.substring(0, i).trim()
        for (sep in listOf("hashes.", "cert.")) if (sep in key) {
            val at = key.indexOf(sep) + sep.length
            key = key.substring(0, at) + key.substring(at).replace("'", "").replace("-", "").lowercase(); break
        }
        val value = body.substring(i + 1).trim().trim('\'')
        return if (value.isEmpty()) null else key to value
    }

    fun sha256Hex(bytes: ByteArray): String = MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
}

/** The index of public lists, MVT's indicators.yaml (a fixed, simple shape; anything else is refused). */
object MiniYaml {
    class Entry(val name: String, val sources: List<String>, val references: List<String>, val owner: String, val repo: String, val branch: String, val path: String)

    fun parseIndex(text: String): List<Entry> {
        val lines = text.lines().filter { it.isNotBlank() && !it.trimStart().startsWith("#") }
        if (lines.firstOrNull()?.trim() != "indicators:") throw ParseError("the indicator index has an unexpected shape")
        val entries = ArrayList<Entry>()
        var cur: MutableMap<String, Any>? = null
        var listKey: String? = null
        var inGithub = false
        fun flush() {
            val c = cur ?: return
            @Suppress("UNCHECKED_CAST") val gh = c["github"] as? Map<String, String>
            if (c["type"] == "github" && gh != null) {
                @Suppress("UNCHECKED_CAST")
                entries += Entry(c["name"] as? String ?: "", c["sources"] as? List<String> ?: emptyList(), c["references"] as? List<String> ?: emptyList(),
                    gh["owner"] ?: throw ParseError("index entry without owner"), gh["repo"] ?: throw ParseError("index entry without repo"),
                    gh["branch"] ?: throw ParseError("index entry without branch"), gh["path"] ?: throw ParseError("index entry without path"))
            }
        }
        for (raw in lines.drop(1)) {
            val indent = raw.length - raw.trimStart().length
            val t = raw.trim()
            if (indent == 2 && t == "-") { flush(); cur = HashMap(); listKey = null; inGithub = false; continue }
            val c = cur ?: throw ParseError("the indicator index has an unexpected shape")
            if (indent == 4 && !t.startsWith("-")) {
                val k = t.substringBefore(":").trim(); val v = t.substringAfter(":", "").trim()
                inGithub = false; listKey = null
                when {
                    k == "github" && v.isEmpty() -> { c["github"] = HashMap<String, String>(); inGithub = true }
                    v.isEmpty() -> { c[k] = ArrayList<String>(); listKey = k }
                    else -> c[k] = v.trim('"', '\'')
                }
            } else if (indent == 6 && t.startsWith("- ") && listKey != null) {
                @Suppress("UNCHECKED_CAST") (c[listKey] as MutableList<String>).add(t.substring(2).trim().trim('"', '\''))
            } else if (indent == 6 && inGithub) {
                @Suppress("UNCHECKED_CAST") (c["github"] as MutableMap<String, String>)[t.substringBefore(":").trim()] = t.substringAfter(":").trim().trim('"', '\'')
            } else throw ParseError("the indicator index has an unexpected shape")
        }
        flush()
        if (entries.isEmpty()) throw ParseError("the indicator index names no list")
        return entries
    }
}
