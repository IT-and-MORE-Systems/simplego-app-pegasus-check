// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2026 IT and More Systems (SimpleGo)
package dev.simplego.pegasus.collector

import android.accessibilityservice.AccessibilityServiceInfo
import android.app.admin.DevicePolicyManager
import android.content.Context
import android.content.Intent
import android.content.pm.ApplicationInfo
import android.content.pm.PackageManager
import android.view.accessibility.AccessibilityManager
import dev.simplego.pegasus.quickcheck.AppInfo
import dev.simplego.pegasus.quickcheck.CaCert
import dev.simplego.pegasus.quickcheck.DeviceSnapshot
import dev.simplego.pegasus.quickcheck.ServiceRef
import dev.simplego.pegasus.quickcheck.SnapshotCollector
import dev.simplego.pegasus.quickcheck.VpnApp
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
 */
class AndroidSnapshotCollector(private val context: Context) : SnapshotCollector {

    override fun collect(): DeviceSnapshot {
        val pm = context.packageManager
        val apps = pm.getInstalledPackages(PackageManager.GET_SIGNING_CERTIFICATES).map { p ->
            val certs = p.signingInfo?.let { if (it.hasMultipleSigners()) it.apkContentsSigners else it.signingCertificateHistory }?.map { it.toByteArray() }.orEmpty()
            AppInfo(
                packageName = p.packageName,
                certSha256 = certs.map { digest("SHA-256", it) }, certSha1 = certs.map { digest("SHA-1", it) }, certMd5 = certs.map { digest("MD5", it) },
                isSystem = (p.applicationInfo?.flags ?: 0) and ApplicationInfo.FLAG_SYSTEM != 0,
            )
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

    private fun digest(alg: String, bytes: ByteArray) = MessageDigest.getInstance(alg).digest(bytes).joinToString("") { "%02x".format(it) }
}
