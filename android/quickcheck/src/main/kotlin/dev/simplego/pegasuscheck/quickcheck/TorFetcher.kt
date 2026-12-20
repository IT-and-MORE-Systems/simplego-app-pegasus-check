// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.InputStream
import java.net.InetSocketAddress
import java.net.Proxy
import java.net.Socket
import java.net.URI
import javax.net.ssl.SSLSocketFactory

fun interface Fetcher {
    /** @return the body of an https GET */
    fun fetch(url: String): ByteArray
}

/**
 * HTTPS through Tor (Orbot on Android listens on 127.0.0.1:9050). The target is given to the proxy as an
 * unresolved name, so the name is resolved by Tor and never by this phone. There is no direct fallback:
 * when Tor is not reachable the fetch fails. Only https, only the known indicator hosts.
 */
class TorFetcher(
    private val socksHost: String = "127.0.0.1",
    private val socksPort: Int = 9050,
    private val allowedHosts: Set<String> = setOf("raw.githubusercontent.com", "check.torproject.org"),
    private val timeoutMs: Int = 90_000,
    private val maxBytes: Int = 64 * 1024 * 1024,
) : Fetcher {

    override fun fetch(url: String): ByteArray = fetch(url, 0)

    private fun fetch(url: String, hops: Int): ByteArray {
        val u = URI(url)
        if (u.scheme != "https" || u.host !in allowedHosts) throw FetchError("address not allowed: only https to the known indicator hosts")
        val raw = Socket(Proxy(Proxy.Type.SOCKS, InetSocketAddress(socksHost, socksPort)))
        try {
            raw.soTimeout = timeoutMs
            try {
                raw.connect(InetSocketAddress.createUnresolved(u.host, 443), timeoutMs)   // unresolved: Tor resolves the name
            } catch (e: java.io.IOException) {
                throw TorUnavailable("Tor is not reachable (is Orbot running?)")
            }
            val tls = (SSLSocketFactory.getDefault() as SSLSocketFactory).createSocket(raw, u.host, 443, true) as javax.net.ssl.SSLSocket
            tls.startHandshake()
            val path = (u.rawPath.ifEmpty { "/" }) + (u.rawQuery?.let { "?$it" } ?: "")
            tls.outputStream.write(("GET $path HTTP/1.0\r\nHost: ${u.host}\r\nUser-Agent: simplego-pegasus-check\r\nAccept-Encoding: identity\r\nConnection: close\r\n\r\n").toByteArray())
            tls.outputStream.flush()
            val (status, headers, body) = readResponse(tls.inputStream)
            if (status in setOf(301, 302, 307, 308) && hops < 3) {
                val loc = headers["location"] ?: throw FetchError("redirect without a location")
                return fetch(u.resolve(loc).toString(), hops + 1)
            }
            if (status != 200) throw FetchError("server answered $status")
            return body
        } catch (e: java.io.IOException) {
            throw FetchError("the download failed: " + e.javaClass.simpleName)
        } finally {
            raw.close()
        }
    }

    private fun readResponse(input: InputStream): Triple<Int, Map<String, String>, ByteArray> {
        val all = ByteArrayOutputStream()
        val buf = ByteArray(8192)
        while (true) {
            val n = input.read(buf)
            if (n < 0) break
            all.write(buf, 0, n)
            if (all.size() > maxBytes + 65536) throw FetchError("the file is too large")
        }
        val bytes = all.toByteArray()
        val sep = indexOf(bytes, "\r\n\r\n".toByteArray())
        if (sep < 0) throw FetchError("unexpected answer")
        val head = String(bytes, 0, sep, Charsets.ISO_8859_1).split("\r\n")
        val status = head[0].split(" ").getOrNull(1)?.toIntOrNull() ?: throw FetchError("unexpected answer")
        val headers = head.drop(1).mapNotNull { l -> l.indexOf(':').takeIf { it > 0 }?.let { l.substring(0, it).lowercase() to l.substring(it + 1).trim() } }.toMap()
        val body = bytes.copyOfRange(sep + 4, bytes.size)
        if (body.size > maxBytes) throw FetchError("the file is too large")
        return Triple(status, headers, body)
    }

    private fun indexOf(h: ByteArray, n: ByteArray): Int {
        outer@ for (i in 0..h.size - n.size) { for (j in n.indices) if (h[i + j] != n[j]) continue@outer; return i }
        return -1
    }

    /** Tor's own check service says whether this connection really goes through Tor. */
    fun isTor(): Boolean = try { JSONObject(String(fetch("https://check.torproject.org/api/ip"))).optBoolean("IsTor") } catch (e: org.json.JSONException) { false }
}
