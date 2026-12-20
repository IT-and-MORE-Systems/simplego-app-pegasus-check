// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import java.io.File
import java.security.SecureRandom
import javax.crypto.Cipher
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.SecretKeySpec

/** Keys per check. On Android this is backed by the Android Keystore; the tests use [InMemoryKeys]. */
interface CheckKeys {
    fun create(checkId: String): ByteArray
    fun get(checkId: String): ByteArray?
    fun destroy(checkId: String)
}

class InMemoryKeys : CheckKeys {
    private val keys = HashMap<String, ByteArray>()
    override fun create(checkId: String) = ByteArray(32).also { SecureRandom().nextBytes(it); keys[checkId] = it }
    override fun get(checkId: String) = keys[checkId]
    override fun destroy(checkId: String) { keys.remove(checkId)?.fill(0) }
}

/** Encrypted results (AES-256-GCM, the check id is bound as associated data) and a clean delete. */
class ResultStore(private val dir: File, private val keys: CheckKeys) {
    private fun file(id: String) = File(dir, "$id.result")

    fun save(r: QuickResult) {
        dir.mkdirs()
        val key = keys.get(r.checkId) ?: keys.create(r.checkId)
        val nonce = ByteArray(12).also { SecureRandom().nextBytes(it) }
        val c = Cipher.getInstance("AES/GCM/NoPadding")
        c.init(Cipher.ENCRYPT_MODE, SecretKeySpec(key, "AES"), GCMParameterSpec(128, nonce))
        c.updateAAD(("result:" + r.checkId).toByteArray())
        file(r.checkId).writeBytes(nonce + c.doFinal(r.toJson().toByteArray()))
    }

    fun open(id: String): QuickResult {
        val key = keys.get(id) ?: throw FetchError("this result has no key (it was deleted)")
        val raw = file(id).readBytes()
        val c = Cipher.getInstance("AES/GCM/NoPadding")
        c.init(Cipher.DECRYPT_MODE, SecretKeySpec(key, "AES"), GCMParameterSpec(128, raw.copyOfRange(0, 12)))
        c.updateAAD(("result:$id").toByteArray())
        return try { QuickResult.fromJson(String(c.doFinal(raw, 12, raw.size - 12))) } catch (e: java.security.GeneralSecurityException) { throw ParseError("the result is damaged") }
    }

    fun history(): List<QuickResult> = (dir.listFiles { f -> f.name.endsWith(".result") } ?: emptyArray())
        .mapNotNull { runCatching { open(it.name.removeSuffix(".result")) }.getOrNull() }.sortedByDescending { it.createdAt }

    /** Destroy the key first, then overwrite and remove the file. Returns the number of files removed. */
    fun delete(id: String): Int {
        keys.destroy(id)
        val f = file(id)
        if (!f.exists()) return 0
        f.outputStream().use { it.write(ByteArray(f.length().toInt()).also { b -> SecureRandom().nextBytes(b) }); it.fd.sync() }
        return if (f.delete()) 1 else 0
    }

    fun deleteAll(): Int = (dir.listFiles { f -> f.name.endsWith(".result") } ?: emptyArray()).sumOf { delete(it.name.removeSuffix(".result")) }
}
