// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.quickcheck

/** What the quick check reads from the phone. Plain data: the Android side fills it (see the collector module). */
data class AppInfo(
    val packageName: String,
    /** Hashes of the app's signing certificates (DER), lower-case hex. */
    val certSha256: List<String> = emptyList(),
    val certSha1: List<String> = emptyList(),
    val certMd5: List<String> = emptyList(),
    val isSystem: Boolean = false,
    /** Hashes of the app's APK files (base and splits), lower-case hex, only the algorithms the [CollectPlan] asked for. */
    val apkSha256: List<String> = emptyList(),
    val apkSha1: List<String> = emptyList(),
    val apkMd5: List<String> = emptyList(),
)

/**
 * What the collector has to compute, decided by the stored lists: an APK is hashed only with an algorithm for which
 * some list holds file hashes. With no such list nothing is hashed at all.
 */
data class CollectPlan(val apkSha256: Boolean = false, val apkSha1: Boolean = false, val apkMd5: Boolean = false) {
    val hashesApks get() = apkSha256 || apkSha1 || apkMd5
}

data class ServiceRef(val packageName: String, val className: String)

/** An app that can act as a VPN (it declares a VpnService). Android does not list other apps' VPN profiles. */
data class VpnApp(val packageName: String)

/** A CA certificate that the user installed, as its fingerprints. */
data class CaCert(val sha256: String, val sha1: String, val subject: String = "")

data class DeviceSnapshot(
    val apps: List<AppInfo>,
    val deviceAdmins: List<String>,
    val accessibility: List<ServiceRef>,
    val vpnApps: List<VpnApp>,
    val userCaCerts: List<CaCert>,
)

/** The only door to the phone's data. It is called after the consent check and not before. */
fun interface SnapshotCollector {
    fun collect(plan: CollectPlan): DeviceSnapshot
}

class ConsentRequired(message: String) : Exception(message)
class FetchError(message: String) : Exception(message)
class TorUnavailable(message: String) : Exception(message)
class ParseError(message: String) : Exception(message)

/** The keys of a JSON object, through the Android-API call `names()` (the raw `keys()` iterator differs between the JSON copies). */
internal fun org.json.JSONObject.keyList(): List<String> = names()?.let { n -> (0 until n.length()).map { n.getString(it) } } ?: emptyList()
