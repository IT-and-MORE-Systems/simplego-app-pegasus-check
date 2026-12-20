// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasuscheck.collector

import android.accessibilityservice.AccessibilityServiceInfo
import android.app.admin.DevicePolicyManager
import android.content.Context
import android.content.Intent
import android.content.pm.ApplicationInfo
import android.content.pm.PackageManager
import android.view.accessibility.AccessibilityManager
import dev.simplego.pegasuscheck.quickcheck.AppInfo
import dev.simplego.pegasuscheck.quickcheck.CaCert
import dev.simplego.pegasuscheck.quickcheck.CollectPlan
import dev.simplego.pegasuscheck.quickcheck.DeviceSnapshot
import dev.simplego.pegasuscheck.quickcheck.ServiceRef
import dev.simplego.pegasuscheck.quickcheck.SnapshotCollector
import dev.simplego.pegasuscheck.quickcheck.VpnApp
import java.io.File
import java.io.IOException
import java.security.KeyStore
import java.security.MessageDigest

/**
 * Reads the five things of the quick check with public Android APIs. It runs only inside a quick check, after the
 * consent step (QuickCheck.run calls it). Needs the permission QUERY_ALL_PACKAGES to see all apps (Android 11+),
 * which is why this App is distributed by SimpleGo and not by an app store that restricts that permission.
 *
 * Limits, stated in the App: Android does not tell an app which VPN profiles other apps hold, so VPN-capable apps
 * are listed instead; user CA certificates are those in the "user:" part of the system CA store.
 *
 * Compiled in this repository only against the SDK stubs; it has not been installed or run on any phone.
 * APK hashing is done only for the algorithms the plan asks for (see `CollectPlan`).
 */
class AndroidSnapshotCollector(private val context: Context) : SnapshotCollector {

    override fun collect(plan: CollectPlan): DeviceSnapshot {
        val pm = context.packageManager
        val apps = pm.getInstalledPackages(PackageManager.GET_SIGNING_CERTIFICATES).map { p ->
            val certs = p.signingInfo?.let { if (it.hasMultipleSigners()) it.apkContentsSigners else it.signingCertificateHistory }?.map { it.toByteArray() }.orEmpty()
            AppInfo(
                packageName = p.packageName,
                certSha256 = certs.map { digest("SHA-256", it) }, certSha1 = certs.map { digest("SHA-1", it) }, certMd5 = certs.map { digest("MD5", it) },
                isSystem = (p.applicationInfo?.flags ?: 0) and ApplicationInfo.FLAG_SYSTEM != 0,
            ).withApkHashes(p.applicationInfo, plan)
        }
        val dpm = context.getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
        val admins = dpm.activeAdmins.orEmpty().map { it.packageName }
        val am = context.getSystemService(Context.ACCESSIBILITY_SERVICE) as AccessibilityManager
        val accessibility = am.getEnabledAccessibilityServiceList(AccessibilityServiceInfo.FEEDBACK_ALL_MASK)
            .map { ServiceRef(it.resolveInfo.serviceInfo.packageName, it.resolveInfo.serviceInfo.name) }
        val vpn = pm.queryIntentServices(Intent("android.net.VpnService"), 0).map { VpnApp(it.serviceInfo.packageName) }.distinct()
        val ks = KeyStore.getInstance("AndroidCAStore").apply { load(null) }
        val ca = ks.aliases().toList().filter { it.startsWith("user:") }.mapNotNull { alias ->
            ks.getCertificate(alias)?.encoded?.let { CaCert(digest("SHA-256", it), digest("SHA-1", it), "") }
        }
        return DeviceSnapshot(apps, admins, accessibility, vpn, ca)
    }

    /**
     * APK file hashes, only for the algorithms the stored lists hold (the plan), and only for apps that are not
     * part of the system image (a user-installed app, or a system app that was updated). The files are read on this
     * phone in 64 KiB pieces; nothing is copied or sent. An unreadable file is skipped.
     */
    private fun AppInfo.withApkHashes(ai: ApplicationInfo?, plan: CollectPlan): AppInfo {
        if (!plan.hashesApks || ai == null) return this
        val system = ai.flags and ApplicationInfo.FLAG_SYSTEM != 0 && ai.flags and ApplicationInfo.FLAG_UPDATED_SYSTEM_APP == 0
        if (system) return this
        val files = (listOf(ai.sourceDir) + (ai.splitSourceDirs ?: emptyArray())).filterNotNull().map(::File)
        val s256 = ArrayList<String>(); val s1 = ArrayList<String>(); val m5 = ArrayList<String>()
        for (f in files) try {
            val d = listOfNotNull(if (plan.apkSha256) MessageDigest.getInstance("SHA-256") else null, if (plan.apkSha1) MessageDigest.getInstance("SHA-1") else null,
                if (plan.apkMd5) MessageDigest.getInstance("MD5") else null)
            f.inputStream().use { input -> val buf = ByteArray(65536); while (true) { val n = input.read(buf); if (n < 0) break; d.forEach { it.update(buf, 0, n) } } }
            d.forEach { m -> val hex = m.digest().joinToString("") { "%02x".format(it) }; when (m.algorithm) { "SHA-256" -> s256 += hex; "SHA-1" -> s1 += hex; else -> m5 += hex } }
        } catch (e: IOException) { /* skipped */ }
        return copy(apkSha256 = s256, apkSha1 = s1, apkMd5 = m5)
    }

    private fun digest(alg: String, bytes: ByteArray) = MessageDigest.getInstance(alg).digest(bytes).joinToString("") { "%02x".format(it) }
}
