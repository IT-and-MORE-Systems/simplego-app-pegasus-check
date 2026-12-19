# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Honest result wording. Only two headlines exist:

  "No known traces found"   never "clean", never "safe", never "not infected"
  "Suspicious trace found"  never "you are infected"

`FORBIDDEN` lists the words no result text may contain; the tests check every
result text in both languages against it."""
import re

from .i18n import t
from .results import VERDICT_NONE, VERDICT_SUSPICIOUS

FORBIDDEN = {
    "en": ["clean", "safe", "infected", "not infected", "secure", "hacked", "spyware-free", "no spyware",
           "you are not", "nothing found on your phone", "all clear"],
    "de": ["sauber", "sicher", "infiziert", "befallen", "gehackt", "spyware-frei", "keine spyware",
           "unbedenklich", "alles in ordnung", "freigabe"],
}

MODULE_LABELS = {
    "en": {"sms": "Text messages", "whatsapp": "WhatsApp", "safari_history": "Safari history",
           "safari_browser_state": "Safari tabs", "datausage": "Data usage per app",
           "net_datausage": "Data usage per app", "interaction_c": "Contact interactions",
           "tcc": "App permissions", "global_preferences": "System settings",
           "calendar": "Calendar", "manifest": "Backup file list", "backup_info": "Backup information",
           "configuration_profiles": "Configuration profiles", "aqf_files": "Files list",
           "aqf_get_prop": "Device properties", "aqf_packages": "Installed apps",
           "aqf_processes": "Running processes", "aqf_settings": "System settings",
           "root_binaries": "Root tools", "whatsapp_contacts": "WhatsApp contacts",
           "webkit_resource_load_statistics": "Web tracking data"},
    "de": {"sms": "Textnachrichten", "whatsapp": "WhatsApp", "safari_history": "Safari-Verlauf",
           "safari_browser_state": "Safari-Tabs", "datausage": "Datennutzung je App",
           "net_datausage": "Datennutzung je App", "interaction_c": "Kontakt-Interaktionen",
           "tcc": "App-Berechtigungen", "global_preferences": "Systemeinstellungen",
           "calendar": "Kalender", "manifest": "Dateiliste des Backups", "backup_info": "Backup-Informationen",
           "configuration_profiles": "Konfigurationsprofile", "aqf_files": "Dateiliste",
           "aqf_get_prop": "Geräteeigenschaften", "aqf_packages": "Installierte Apps",
           "aqf_processes": "Laufende Prozesse", "aqf_settings": "Systemeinstellungen",
           "root_binaries": "Root-Werkzeuge", "whatsapp_contacts": "WhatsApp-Kontakte",
           "webkit_resource_load_statistics": "Web-Tracking-Daten"},
}
INDICATOR_TYPE = {
    "en": {"domains": "web address", "urls": "link", "processes": "process name", "emails": "e-mail address",
           "file_names": "file name", "file_paths": "file path", "app_ids": "app", "files_sha256": "file fingerprint",
           "files_sha1": "file fingerprint", "files_md5": "file fingerprint", "ios_profile_ids": "configuration profile",
           "android_property_names": "system property"},
    "de": {"domains": "Webadresse", "urls": "Link", "processes": "Prozessname", "emails": "E-Mail-Adresse",
           "file_names": "Dateiname", "file_paths": "Dateipfad", "app_ids": "App", "files_sha256": "Datei-Fingerabdruck",
           "files_sha1": "Datei-Fingerabdruck", "files_md5": "Datei-Fingerabdruck", "ios_profile_ids": "Konfigurationsprofil",
           "android_property_names": "Systemeigenschaft"},
}


def module_label(lang, module):
    return MODULE_LABELS[lang].get(module) or module.replace("_", " ")


def headline(verdict, lang):
    if verdict == VERDICT_SUSPICIOUS:
        return t(lang, "result_susp.headline")
    if verdict == VERDICT_NONE:
        return t(lang, "result_none.headline")
    raise ValueError("unknown verdict")


def describe_match(alert, lang):
    """One line for one matched alert, from the structured fields."""
    kind = INDICATOR_TYPE[lang].get(alert.indicator_type, alert.indicator_type)
    where = "%s, %s" % (module_label(lang, alert.module), kind)
    return t(lang, "result_susp.found_line", where=where, value=alert.indicator_value,
             list=alert.indicator_name or alert.indicator_list)


def render(result, lang, indicator_age_days=None):
    """All texts of a result screen, as plain data for the UI and the tests."""
    out = {"headline": headline(result.verdict, lang), "verdict": result.verdict, "lang": lang}
    fetched, newest = result.indicator_fetch_date or "?", result.newest_indicator_date or "?"
    out["lists_line"] = t(lang, "result.lists_line", fetched=fetched, newest=newest)
    if result.lists_stale and indicator_age_days is not None:
        out["lists_stale"] = t(lang, "result.lists_stale", days=indicator_age_days)
    out["mvt_line"] = t(lang, "result.mvt_line", version=result.mvt_version)
    out["checked_line"] = t(lang, "result.checked_line", modules=len(result.modules),
                            records=sum(m.records for m in result.modules))
    if result.verdict == VERDICT_SUSPICIOUS:
        out["lead"] = t(lang, "result_susp.lead", n=len(result.matches) or sum(
            1 for a in result.alerts if a.level == "CRITICAL"))
        out["found"] = [describe_match(a, lang) if a.indicator_match else
                        "%s: %s" % (module_label(lang, a.module), a.message) for a in result.alerts
                        if a.indicator_match or a.level == "CRITICAL"]
        out["meaning"] = t(lang, "result_susp.meaning")
        out["now"] = [t(lang, "result_susp.now_%d" % i) for i in (1, 2, 3, 4)]
        out["experts"] = [t(lang, "result_susp.help_amnesty"), t(lang, "result_susp.help_accessnow"),
                          t(lang, "result_susp.help_rsf")]
    else:
        out["lead"] = t(lang, "result_none.lead")
        out["not_proof"] = t(lang, "result_none.not_proof")
        out["next"] = [t(lang, "result_none.next_%d" % i) for i in (1, 2, 3)]
        if result.notes:
            out["notes_line"] = t(lang, "result_none.notes_line", n=len(result.notes))
    return out


def all_strings(rendered):
    for v in rendered.values():
        if isinstance(v, str):
            yield v
        elif isinstance(v, list):
            for x in v:
                yield x


def forbidden_hits(text, lang):
    low = text.lower()
    return [w for w in FORBIDDEN[lang] if re.search(r"(?<![a-zäöüß])" + re.escape(w) + r"(?![a-zäöüß])", low)]
