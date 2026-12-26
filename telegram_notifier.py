"""
Telegram notification module for LinkedIn Job Tracker.
Sends formatted alerts via Telegram Bot API.
"""

import urllib.error
import urllib.request
import urllib.parse
import json
import html
import logging
from typing import Dict, Any, List, Optional

from scraper_utils import is_safe_http_url
from telegram_responses import response_keyboard

logger = logging.getLogger(__name__)

# Telegram rejects messages over 4096 characters.
TELEGRAM_MESSAGE_LIMIT = 4000


_SOURCE_PRESENTATIONS = (
    ("djinni", "🟢 <b>Источник:</b> Djinni.co", "Открыть вакансию на Djinni"),
    ("dou", "🟡 <b>Источник:</b> DOU (jobs.dou.ua)", "Открыть вакансию на DOU"),
    ("nofluff", "🔴 <b>Источник:</b> No Fluff Jobs (nofluffjobs.com)", "Открыть вакансию на No Fluff Jobs"),
    ("justjoin", "🟣 <b>Источник:</b> JustJoin.it", "Открыть вакансию на JustJoin.it"),
    ("adzuna", "🟧 <b>Источник:</b> Adzuna (api.adzuna.com)", "Открыть вакансию на Adzuna"),
    ("arbeitnow", "🌐 <b>Источник:</b> Arbeitnow (arbeitnow.com)", "Открыть вакансию на Arbeitnow"),
    ("greenhouse", "🌱 <b>Источник:</b> Greenhouse (Direct ATS)", "Открыть вакансию на Greenhouse"),
    ("lever", "⚡ <b>Источник:</b> Lever (Direct ATS)", "Открыть вакансию на Lever"),
    ("ashby", "🪐 <b>Источник:</b> Ashby (Direct ATS)", "Открыть вакансию на Ashby"),
    ("workable", "🧩 <b>Источник:</b> Workable (Direct ATS)", "Открыть вакансию на Workable"),
    ("smartrecruiters", "🏢 <b>Источник:</b> SmartRecruiters (Direct ATS)", "Открыть вакансию на SmartRecruiters"),
    ("recruitee", "🧩 <b>Источник:</b> Recruitee (Direct ATS)", "Открыть вакансию на Recruitee"),
    ("personio", "🇪🇺 <b>Источник:</b> Personio (Direct ATS)", "Открыть вакансию на Personio"),
    ("himalayas", "🏔️ <b>Источник:</b> Himalayas (himalayas.app)", "Открыть вакансию на Himalayas"),
    ("remotive", "🚀 <b>Источник:</b> Remotive (remotive.com)", "Открыть вакансию на Remotive"),
    ("workremotely.eu", "🌍 <b>Источник:</b> WorkRemotely.eu", "Открыть вакансию на WorkRemotely.eu"),
    ("jobicy", "🟠 <b>Источник:</b> Jobicy", "Открыть вакансию на Jobicy"),
    ("remote ok", "🌍 <b>Источник:</b> Remote OK", "Открыть вакансию на Remote OK"),
    ("working nomads", "🧳 <b>Источник:</b> Working Nomads", "Открыть вакансию на Working Nomads"),
    ("eurojobs", "🇪🇺 <b>Источник:</b> EuroJobs (eurojobs.ai)", "Открыть вакансию на EuroJobs"),
    ("freehire", "🆓 <b>Источник:</b> FreeHire (freehire.me)", "Открыть вакансию на FreeHire"),
    ("techjobs", "🇮🇪 <b>Источник:</b> TechJobs.ie", "Открыть вакансию на TechJobs.ie"),
    ("workremote.ie", "🇮🇪 <b>Источник:</b> WorkRemote.ie", "Открыть вакансию на WorkRemote.ie"),
    ("morgan mckinley", "🇮🇪 <b>Источник:</b> Morgan McKinley", "Открыть вакансию на Morgan McKinley"),
    ("back to work connect", "🇮🇪 <b>Источник:</b> Back to Work Connect", "Открыть вакансию на Back to Work Connect"),
    ("jobgether", "🌐 <b>Источник:</b> Jobgether (jobgether.com)", "Открыть вакансию на Jobgether"),
    ("reperio", "🇮🇪 <b>Источник:</b> Reperio Human Capital", "Открыть вакансию на Reperio"),
    ("realtime", "🇮🇪 <b>Источник:</b> RealTime Recruitment", "Открыть вакансию на RealTime"),
    ("archer", "🇮🇪 <b>Источник:</b> Archer Recruitment", "Открыть вакансию на Archer"),
)
_DEFAULT_SOURCE_PRESENTATION = ("🔵 <b>Источник:</b> LinkedIn", "Открыть вакансию на LinkedIn")


def _resolve_source_presentation(source: str) -> tuple[str, str]:
    """Return (badge_html, link_text) for a job source name."""
    normalized = (source or "").lower()
    for token, badge, link_text in _SOURCE_PRESENTATIONS:
        if token in normalized:
            return badge, link_text
    return _DEFAULT_SOURCE_PRESENTATION


class TelegramNotifier:
    def __init__(self, bot_token: Optional[str], chat_id: Optional[str], answer_buttons: bool = False):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.answer_buttons = answer_buttons

    @property
    def is_configured(self) -> bool:
        return bool(self.bot_token and self.chat_id)

    def call_api(self, method: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Call a Bot API method and return its response, or {"ok": False} if Telegram is unreachable."""
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{self.bot_token}/{method}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    return json.loads(resp.read())
            except urllib.error.HTTPError as error:
                return json.loads(error.read())
        except (OSError, ValueError) as exc:
            logger.warning("Telegram %s failed: %s", method, type(exc).__name__)
            return {"ok": False}

    def send_message(
        self,
        text: str,
        parse_mode: str = "HTML",
        disable_preview: bool = False,
        reply_markup: Optional[Dict[str, Any]] = None,
    ) -> bool:
        if not self.is_configured:
            logger.warning("Telegram notifier is not configured (missing token or chat_id).")
            return False

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": disable_preview,
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup
        data = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}

        req = urllib.request.Request(url, data=data, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                if resp.status == 200:
                    return True
                logger.error(f"Telegram API error status: {resp.status}")
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")
        return False

    def send_skip_digest(self, jobs: List[Dict[str, Any]]) -> List[str]:
        """Send low-match jobs as compact lists. Returns the IDs that were delivered."""
        header = f"⚪ <b>Слабые совпадения за день: {len(jobs)}</b>\n"
        batches: List[tuple[str, List[str]]] = []
        text, ids = header, []
        for job in jobs:
            title = html.escape(str(job.get("title") or "Untitled")[:150])
            company = html.escape(str(job.get("company") or "Unknown Company")[:80])
            url = str(job.get("url") or "").strip()
            if is_safe_http_url(url):
                title = f'<a href="{html.escape(url, quote=True)}">{title}</a>'
            score = f"{job['score']}/100 · " if job.get("score") is not None else ""
            line = f"\n• {score}{title} — {company}"
            if ids and len(text) + len(line) > TELEGRAM_MESSAGE_LIMIT:
                batches.append((text, ids))
                text, ids = header, []
            text += line
            ids.append(job["id"])
        if ids:
            batches.append((text, ids))

        delivered: List[str] = []
        for text, ids in batches:
            if not self.send_message(text, disable_preview=True):
                break
            delivered += ids
        return delivered

    def send_job_alert(self, job: Dict[str, Any], snippet: str = "", workplace_type: str = "remote") -> bool:
        """Formats and sends a single job alert."""
        title = html.escape(job.get("title", "Untitled"))
        company = html.escape(job.get("company", "Unknown Company"))
        location = html.escape(job.get("location", "Remote"))
        url = job.get("url", "")
        raw_keyword = job.get("keyword", "")
        keyword = html.escape(raw_keyword)
        source = job.get("source", "LinkedIn")
        salary = html.escape(job.get("salary", ""))

        source_badge, link_text = _resolve_source_presentation(source)

        if workplace_type == "remote":
            work_type_badge = "🏡 <b>Формат:</b> <b>Remote (Удалёнка)</b>"
        elif workplace_type == "hybrid":
            work_type_badge = "⚠️ <b>Формат:</b> <b>Hybrid (Дни в офисе)</b>"
        elif workplace_type == "onsite":
            work_type_badge = "🏢 <b>Формат:</b> <b>On-site (Офис)</b>"
        else:
            work_type_badge = "❓ <b>Формат:</b> Не подтверждён"

        region = html.escape(job.get("region", ""))
        region_badge = f"\n🌍 <b>Регион поиска:</b> {region}" if region else ""
        posted_date = str(job.get("posted_date") or "").strip()[:10]
        if posted_date:
            safe_posted = html.escape(posted_date)
            age_days = job.get("match_age_days")
            if isinstance(age_days, int) and not isinstance(age_days, bool) and age_days >= 0:
                date_line = f"\n📅 <b>Дата:</b> {safe_posted} ({age_days} дн. назад)"
            else:
                date_line = f"\n📅 <b>Дата:</b> {safe_posted}"
        else:
            date_line = ""
        salary_line = f"\n💰 <b>Зарплата:</b> {salary}" if salary else ""
        employment_type = html.escape(job.get("employment_type", ""))
        employment_line = f"\n🧾 <b>Тип:</b> {employment_type}" if employment_type else ""
        match_line = ""
        match_score = job.get("match_score")
        if match_score is not None:
            matched_list = [html.escape(str(item)) for item in (job.get("match_matched") or []) if str(item).strip()]
            missing_list = [html.escape(str(item)) for item in (job.get("match_missing") or []) if str(item).strip()]
            flags_list = [html.escape(str(item)) for item in (job.get("match_flags") or []) if str(item).strip()]
            verdict_raw = str(job.get("match_verdict") or "").strip()
            verdict_badges = {
                "Apply": "🟢 Apply",
                "Consider": "🟡 Consider",
                "Skip": "⚪ Skip",
            }
            verdict_text = verdict_badges.get(verdict_raw, html.escape(verdict_raw))
            verdict_suffix = f" · {verdict_text}" if verdict_text else ""
            matched_suffix = f" ({', '.join(matched_list)})" if matched_list else ""
            match_line = f"\n📊 <b>Совпадение:</b> {html.escape(str(match_score))}/100{verdict_suffix}{matched_suffix}"
            detail_parts = []
            if missing_list:
                detail_parts.append(f"пробелы: {', '.join(missing_list)}")
            if flags_list:
                detail_parts.append(", ".join(flags_list))
            if detail_parts:
                match_line += f"\n   <i>{' | '.join(detail_parts)}</i>"
        if not raw_keyword:
            keyword_line = ""
        elif "(" in raw_keyword or '"' in raw_keyword:
            keyword_line = f"\n🔎 <b>Поиск:</b> <code>{keyword}</code>"
        else:
            keyword_line = f"\n🔎 <b>Поиск:</b> #{keyword.replace(' ', '_')}"

        screening_reminder = ""
        if "linkedin" in source.lower():
            screening_reminder = (
                "\n\n⚠️ <b>Перед Easy Apply:</b> проверь вопросы работодателя "
                "и укажи реальный стаж. Screening-требования LinkedIn могут "
                "не отображаться в этой карточке."
            )

        msg = (
            f"🎯 <b>{title}</b>\n\n"
            f"{source_badge}\n"
            f"🏢 <b>Компания:</b> {company}\n"
            f"📍 <b>Локация:</b> {location}\n"
            f"{work_type_badge}{region_badge}{date_line}{salary_line}{employment_line}{keyword_line}{match_line}"
            f"{screening_reminder}\n"
        )

        if snippet:
            clean_snippet = html.escape(snippet)
            msg += f"\n📝 <b>Выжимка:</b>\n<i>{clean_snippet}</i>\n"

        raw_url = (url or "").strip()
        application_url = (job.get("application_url") or "").strip()
        if is_safe_http_url(application_url) and application_url != raw_url:
            safe_application_url = html.escape(application_url, quote=True)
            msg += f'\n🔗 <a href="{safe_application_url}">Откликнуться на сайте компании</a>'
            if is_safe_http_url(raw_url):
                safe_url = html.escape(raw_url, quote=True)
                msg += f'\n📄 <a href="{safe_url}">{link_text}</a>'
        elif is_safe_http_url(raw_url):
            safe_url = html.escape(raw_url, quote=True)
            msg += f'\n🔗 <a href="{safe_url}">{link_text}</a>'

        if self.answer_buttons:
            return self.send_message(msg, reply_markup=response_keyboard(job["id"]))
        return self.send_message(msg)
