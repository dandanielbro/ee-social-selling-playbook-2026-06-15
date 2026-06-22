#!/usr/bin/env python3
from __future__ import annotations

import html
import json
import re
from pathlib import Path


SITE_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
SOURCE_JSON = WORKSPACE_ROOT / "output/ubo-ee-medical-aesthetics-2026-06-15/2026-06-15_乾媽醫美分析.json"
HOME_PAGE = SITE_ROOT / "index.html"
TRANSCRIPT_DIR = SITE_ROOT / "transcript"

PAGE_TITLE = "從名片到成交：EE 拆解乾媽醫美的社群成交路徑"
PAGE_DESCRIPTION = "EE 以乾媽 / Carol 的女力品牌案例，拆解共同敵人、身份升級、IG / 限動 / LINE 群分工，以及禮物約見與假設成交法。"
TRANSCRIPT_NOTE = (
    "完整逐字稿依本機 Whisper large-v3-turbo 轉錄結果整理，已移除開場閒聊與結尾音訊測試，"
    "並修正常見錯詞。未做 speaker diarization，本頁以 EE 為主要講者保守呈現，學員插話仍保留在正文。"
)
SUMMARY_ONE_LINER = (
    "這場 EE 內訓不是在講單一產品，而是在拆一條社群成交線：先用案例與共同敵人抓住人，"
    "再用身份升級、貼文調頻、限動陪伴和 LINE 群低門檻買單，把人一路推到成交。"
)

START_CUTOFF_MS = 174_000
END_CUTOFF_MS = 6_660_000
EXCLUDED_RANGES_MS = [
    # Whisper 在開場這段連續出現幻聽，保留前面名片暖場後直接跳過。
    (200_000, 297_430),
]

REPLACEMENTS = {
    "Karo": "Carol",
    "Carol的": "Carol 的",
    "IG的": "IG 的",
    "Line社群": "LINE 社群",
    "Line群": "LINE 群",
    "Line 群": "LINE 群",
    "Line @": "LINE @",
    "賴群": "LINE 群",
    "線動": "限動",
    "憲動": "限動",
    "調評": "調頻",
    "出衝性": "服從性",
    "服從性設施": "服從性測試",
    "竹字稿": "逐字稿",
    "Peter過": "劈腿過",
    "上凱刀": "上凱道",
    "男性媽媽": "單親媽媽",
    "入櫃": "入會",
}

FILLER_TEXTS = {
    "嗯",
    "對",
    "喔",
    "蛤",
    "啊",
    "好",
    "欸",
    "OK",
    "OKOK",
    "哈哈",
    "哈哈哈",
    "呵呵",
    "呵呵呵",
    "我想要吃一吃看",
    "我剛剛是用耳機講話",
}

NOISE_SUBSTRINGS = {
    "自己人生的老款",
    "我想要吃一吃看",
    "我剛剛是用耳機講話",
}

SUMMARY_HIGHLIGHTS = [
    "EE 把品牌名片當成顯微鏡，不先討論產品功能，而是先拆受眾會自動腦補什麼故事。",
    "他認為創業第一步不是把產品講滿，而是先設計出一個值得被共同討厭的敵人。",
    "敵人不只分外部對象，還能一路升級成內在卡點與身份焦慮，讓受眾自己想離開原本的狀態。",
    "在這套框架裡，真正賣的不是產品，而是從原本身份跳到下一個身份的可能性。",
    "IG 貼文負責調頻，讓價值觀先對上；限動負責陪伴感，把前面的價值訊號收斂成行動衝動。",
    "LINE 群不是讓大家隨便聊天，而是做服從性測試、低門檻買單與從眾效應。",
    "成交不是硬賣，而是讓對方先投票給一種未來，再自然接受產品或合作。",
    "後段的假設成交法、禮物約見與信任分級，都是把『先讓對方站進場景裡』這件事做到極致。"
]

ACTION_CHECKLIST = [
    "先拿一個真實案例來反向工程：它到底在勾起誰的情緒、替誰命名敵人、承諾誰能變成什麼樣子。",
    "不要只停在外部敵人，試著把敵人一路推到內在卡點與身份焦慮，讓受眾自己想離開原本的狀態。",
    "把貼文和短影片當成調頻器，先讓認同你價值觀的人留下來。",
    "把限動當成陪伴工具，用日常、感受與臨門一句話，把前面的價值觀收斂成想私訊你的衝動。",
    "LINE 群要有目的，不是閒聊區；可以用團購、小商品或低門檻福利，測試對方會不會先為你這個人買單。",
    "約見時觀察對方追問程度，分出 A、B、C 級信任層級，再決定要不要繼續投入時間。"
]

SECTIONS = [
    {
        "id": "section-01",
        "start_sec": 174,
        "title": "先別急著賣：從一張名片拆受眾在腦補什麼",
        "tag": "案例拆解",
        "summary": "EE 先拿乾媽 / Carol 的女力品牌名片做暖身，不是看版面漂不漂亮，而是追問每一句話在勾起什麼聯想、在替誰說話、又在讓誰想像自己也能變成那樣的人。"
    },
    {
        "id": "section-02",
        "start_sec": 1066,
        "title": "共同敵人是創業第一步，不是產品規格",
        "tag": "假想敵人",
        "summary": "EE 把第一個核心講得很直：創業或行銷不是先把服務優點講完，而是先設計出一個值得被共同討厭的敵人。對 Carol 來說，敵人不是她明說的某個人，而是讓女性受傷、失望或被壓抑的那個結構。"
    },
    {
        "id": "section-03",
        "start_sec": 1738,
        "title": "敵人有層次：外部對象、內在卡點、再到身份焦慮",
        "tag": "層次升級",
        "summary": "EE 進一步把假想敵人拆成多層。最外層是老闆、前夫、主管這種真實存在的人；再往內，是『被控制、被否定、動不起來的自己』；更高一層，則是你不想再待在原本身份裡的焦慮。"
    },
    {
        "id": "section-04",
        "start_sec": 2033,
        "title": "真正賣的不是產品，而是身份升級的可能性",
        "tag": "身份升級",
        "summary": "當敵人升級到身份層，受眾會開始想像自己不只是擺脫某個人，而是離開『婚姻失敗的人』『一輩子上班族』這些不想待著的身份。EE 直白指出：很多專案賣的不是機會也不是產品，而是身份。"
    },
    {
        "id": "section-05",
        "start_sec": 3028,
        "title": "IG 貼文是調頻器，限動負責把人陪到會行動",
        "tag": "內容分工",
        "summary": "進到實操段後，EE 開始拆渠道職能。貼文和短影片的工作是調頻，讓價值觀對上；限動的工作是陪伴感，把前面看過的價值與故事收斂成『我是不是該私訊一下』的行動衝動。"
    },
    {
        "id": "section-06",
        "start_sec": 3317,
        "title": "LINE 群不是聊天區，而是低門檻買單與服從性測試",
        "tag": "私域設計",
        "summary": "EE 不把 LINE 群當成自由聊天場，而是把它設計成被動式行動入口：免費進、可以帶貨、可以開團購，目的不是營造熱鬧，而是測試對方會不會先為你這個人做一次小買單。"
    },
    {
        "id": "section-07",
        "start_sec": 3815,
        "title": "社群做到夠穩時，成交其實是在投票給一種未來",
        "tag": "自然成交",
        "summary": "當共同敵人、身份升級、陪伴感和私群設計都到位，社群就不只是社群，而會變成部落。EE 認為這時成交是自然發生的，因為對方投票的不是產品，而是『跟著這群人我會變成不一樣的自己』。"
    },
    {
        "id": "section-08",
        "start_sec": 4258,
        "title": "信任感不是演出來的，而是日常裡有人願意先做決定",
        "tag": "人設與信任",
        "summary": "在回答學員特質問題時，EE 把信任感拉回生活細節：誰在團體裡願意先提議、先結帳、先照顧人，誰就會自然變成能讓人信任的節點。這種日常決定，比硬背話術更像真正的人設基底。"
    },
    {
        "id": "section-09",
        "start_sec": 5180,
        "title": "假設成交法：先讓對方站進場景裡，再讓選擇變得尷尬",
        "tag": "現場成交",
        "summary": "後段的假設成交法非常具體：先把潛在對象帶進公司、介紹給櫃台、讓大家先把他當成未來夥伴，讓他先感受自己『好像已經在裡面』，再利用群體稱讚與場景預設推高加入意願。"
    },
    {
        "id": "section-10",
        "start_sec": 6442,
        "title": "送禮約見與 A / B / C 信任分級：誰值得繼續投入時間",
        "tag": "信任篩選",
        "summary": "最後 EE 回到實際約見：約吃飯、說有禮物、觀察對方追問程度，再把人分成 A、B、C 級信任。真正值得投時間的人，通常不是你講很多產品細節之後才願意見，而是在還不知道內容時就願意先相信你。"
    },
]


def ts_from_seconds(total_seconds: int) -> str:
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def row_id(seconds: int) -> str:
    return f"t-{seconds:06d}"


def clean_text(text: str) -> str:
    text = text.strip()
    for source, target in REPLACEMENTS.items():
        text = text.replace(source, target)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s*([,，。！？；：])\s*", r"\1", text)
    return text.strip()


def is_filler(text: str) -> bool:
    return text in FILLER_TEXTS or re.fullmatch(r"(哈|呵|喂|欸|嗯|喔|對){1,4}", text) is not None


def is_noise(text: str) -> bool:
    if is_filler(text):
        return True
    return any(fragment in text for fragment in NOISE_SUBSTRINGS)


def sentence_join(parts: list[str]) -> str:
    out: list[str] = []
    seen = ""
    repeat_count = 0

    for part in parts:
        piece = clean_text(part)
        if not piece or is_noise(piece):
            continue

        if piece == seen:
            repeat_count += 1
            if repeat_count >= 2:
                continue
        else:
            seen = piece
            repeat_count = 0

        if out and not re.search(r"[，。！？；：]$", out[-1]):
            out[-1] += "。"
        out.append(piece)

    if not out:
        return ""

    return "".join(out).strip("。") + "。"


def load_segments() -> list[dict[str, object]]:
    data = json.loads(SOURCE_JSON.read_text(encoding="utf-8"))
    raw_segments = data["transcription"]
    segments: list[dict[str, object]] = []

    for item in raw_segments:
        start_ms = int(item["offsets"]["from"])
        end_ms = int(item["offsets"]["to"])
        if start_ms < START_CUTOFF_MS or end_ms > END_CUTOFF_MS:
            continue
        if any(start_ms < blocked_end and end_ms > blocked_start for blocked_start, blocked_end in EXCLUDED_RANGES_MS):
            continue

        text = clean_text(str(item["text"]))
        if not text or is_noise(text):
            continue

        segments.append(
            {
                "start_ms": start_ms,
                "end_ms": end_ms,
                "start_sec": start_ms // 1000,
                "end_sec": max(start_ms // 1000, end_ms // 1000),
                "text": text,
            }
        )

    return segments


def merge_segments(segments: list[dict[str, object]]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    current: list[dict[str, object]] = []
    char_count = 0

    def flush() -> None:
        nonlocal current, char_count
        if not current:
            return

        text = sentence_join([str(item["text"]) for item in current])
        if not text:
            current = []
            char_count = 0
            return

        start_sec = int(current[0]["start_sec"])
        end_sec = int(current[-1]["end_sec"])
        rows.append(
            {
                "id": row_id(start_sec),
                "time": ts_from_seconds(start_sec),
                "speaker": "EE（主講）",
                "start_sec": start_sec,
                "end_sec": end_sec,
                "text": text,
            }
        )
        current = []
        char_count = 0

    for segment in segments:
        if current:
            gap_ms = int(segment["start_ms"]) - int(current[-1]["end_ms"])
            span_sec = int(segment["end_sec"]) - int(current[0]["start_sec"])
            if gap_ms > 2600 or char_count > 180 or span_sec > 42:
                flush()
        current.append(segment)
        char_count += len(str(segment["text"]))

    flush()
    return rows


def assign_section_anchors(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    anchored: list[dict[str, object]] = []
    for section in SECTIONS:
        anchor = next(
            (row for row in rows if int(row["start_sec"]) >= int(section["start_sec"])),
            rows[-1],
        )
        anchored.append(
            {
                **section,
                "anchor_id": str(anchor["id"]),
                "anchor_time": str(anchor["time"]),
            }
        )
    return anchored


def render_event_page(sections: list[dict[str, object]]) -> str:
    toc_items = "\n".join(
        f'<a class="toc-link toc-level-3" href="./transcript/#{html.escape(str(section["anchor_id"]))}">{html.escape(str(section["anchor_time"]))}｜{html.escape(str(section["title"]))}</a>'
        for section in sections
    )
    guide_items = "\n".join(
        f'<li><a href="./transcript/#{html.escape(str(section["anchor_id"]))}"><strong>{html.escape(str(section["anchor_time"]))}｜{html.escape(str(section["title"]))}</strong></a>：{html.escape(str(section["summary"]))}</li>'
        for section in sections
    )
    key_points = "\n".join(f"<li>{html.escape(item)}</li>" for item in SUMMARY_HIGHLIGHTS)
    action_points = "\n".join(f"<li>{html.escape(item)}</li>" for item in ACTION_CHECKLIST)
    quotes = [
        "你創業的時候，不是想說我產品要多好。",
        "先想的是，有沒有一個值得被大家共同討厭的敵人。",
        "它不是賣機會也不是賣產品，它主要的就是賣身份。",
        "IG 的貼文，我把它的功能叫做調頻。",
        "限動要幹的事情，就叫陪伴感。",
        "我要做服從性的這個測試。",
        "成交它會自然發生。",
    ]
    quote_items = "\n".join(
        f"<p><strong>EE：</strong>「{html.escape(item)}」</p>" for item in quotes
    )
    card_signal_points = "\n".join(
        [
            "<li><strong>單親媽媽</strong> 先讓特定女性覺得「她懂我的處境」。</li>",
            "<li><strong>孵化過千網紅</strong> 不是在講方法細節，而是在第一眼先做社會證明。</li>",
            "<li><strong>協助數百位女性實現數位游牧生活</strong> 把受眾從一般女性收窄成「想要更自由人生的人」。</li>",
            "<li><strong>在這裡我說故事，也分享成功的秘訣</strong> 讓內容定位不是冷知識，而是有人走過、也願意帶你走。</li>",
        ]
    )
    bio_signal_points = "\n".join(
        [
            "<li><strong>商業導航教練／個人品牌／創業領航</strong> 先把她定位成能帶人穿越的人，不只是創作者。</li>",
            "<li><strong>4 個月、七位數、8 位數</strong> 用明確數字把懷疑先壓下去。</li>",
            "<li><strong>把走過的泥濘變成你能複製的百人裂變系統</strong> 把個人逆襲翻成可複製的方法論。</li>",
            "<li><strong>如果你不想再單打獨鬥，DM我</strong> 這句 CTA 打的不是功能，而是孤軍奮戰者的身份焦慮。</li>",
        ]
    )
    enemy_layers = "\n".join(
        [
            """
            <article class="layer-card">
              <p class="layer-index">Layer 1</p>
              <h3>外部敵人</h3>
              <p>前夫、老闆、主管、那些讓人受傷或被壓抑的人與結構。這一層最容易講，也最容易讓人立刻站隊。</p>
            </article>
            """.strip(),
            """
            <article class="layer-card">
              <p class="layer-index">Layer 2</p>
              <h3>內在卡點</h3>
              <p>不是只有外面的人有問題，而是「我是不是已經被困住、被否定、動不起來了」。敵人開始從外部往自己身上滲透。</p>
            </article>
            """.strip(),
            """
            <article class="layer-card">
              <p class="layer-index">Layer 3</p>
              <h3>身份焦慮</h3>
              <p>最後受眾真正想逃離的，往往不是某個人，而是「我是不是會一直活在這個身份裡」。這裡才是成交動能最大的地方。</p>
            </article>
            """.strip(),
        ]
    )
    channel_steps = "\n".join(
        [
            """
            <article class="channel-step">
              <span class="channel-badge">01</span>
              <h3>IG 貼文</h3>
              <p class="channel-role">調頻</p>
              <p>先讓價值觀對上，讓對的人一看到就覺得「這個人在講我」。</p>
            </article>
            """.strip(),
            """
            <article class="channel-step">
              <span class="channel-badge">02</span>
              <h3>限動</h3>
              <p class="channel-role">陪伴感</p>
              <p>把公開內容的觀點變成熟悉感，讓人開始覺得她不是陌生帳號，而是有人味的人。</p>
            </article>
            """.strip(),
            """
            <article class="channel-step">
              <span class="channel-badge">03</span>
              <h3>LINE 群</h3>
              <p class="channel-role">服從性測試</p>
              <p>不是閒聊區，而是低門檻小買單、團購、從眾感與願不願意先行動的測試場。</p>
            </article>
            """.strip(),
            """
            <article class="channel-step">
              <span class="channel-badge">04</span>
              <h3>成交</h3>
              <p class="channel-role">對未來投票</p>
              <p>當前面三層都穩，成交就不像硬推，而像是對「我想成為誰」的表態。</p>
            </article>
            """.strip(),
        ]
    )
    trust_tiers = "\n".join(
        [
            """
            <article class="tier-card tier-a">
              <p class="tier-label">A 級</p>
              <h3>先相信你的人</h3>
              <p>還不知道細節就願意見、願意追問、願意先靠近。這種人值得投入最多時間。</p>
            </article>
            """.strip(),
            """
            <article class="tier-card tier-b">
              <p class="tier-label">B 級</p>
              <h3>有興趣但還在觀望</h3>
              <p>會看、會問，但需要更多陪伴與場景感。適合繼續養熟，不急著逼單。</p>
            </article>
            """.strip(),
            """
            <article class="tier-card tier-c">
              <p class="tier-label">C 級</p>
              <h3>資訊型旁觀者</h3>
              <p>只想知道內容，不想先走進關係。這種人不一定不能成交，但不該先吃掉你的精力。</p>
            </article>
            """.strip(),
        ]
    )
    close_steps = "\n".join(
        [
            """
            <article class="close-step">
              <span>1</span>
              <div><strong>先讓對方進場景</strong><p>不是先講產品，而是先讓對方走進你的空間、群體與未來位置。</p></div>
            </article>
            """.strip(),
            """
            <article class="close-step">
              <span>2</span>
              <div><strong>先被當成已經是自己人</strong><p>介紹給夥伴、櫃台、團隊，讓環境先替你塑造「你已經在裡面」的感受。</p></div>
            </article>
            """.strip(),
            """
            <article class="close-step">
              <span>3</span>
              <div><strong>讓不加入開始顯得尷尬</strong><p>當場景和群體都在默認他會加入時，選擇退出會變得比較不自然。</p></div>
            </article>
            """.strip(),
            """
            <article class="close-step">
              <span>4</span>
              <div><strong>成交變成順水推舟</strong><p>真正有力的成交不是高壓，而是讓對方覺得自己只是在順著已經開始的未來往前走。</p></div>
            </article>
            """.strip(),
        ]
    )
    section_cards = "\n".join(
        f"""
        <section class="insight-card">
          <p class="insight-tag">{html.escape(str(section["tag"]))}</p>
          <h3>{html.escape(str(section["title"]))}</h3>
          <p>{html.escape(str(section["summary"]))}</p>
        </section>
        """.strip()
        for section in sections[:6]
    )
    return f"""<!doctype html>
<html lang="zh-Hant">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(PAGE_TITLE)}｜EE</title>
  <meta name="description" content="{html.escape(PAGE_DESCRIPTION)}">
  <link rel="stylesheet" href="./event-page.css">
  <style>
    .home-button {{ position: fixed; top: 14px; left: 14px; z-index: 10; display: inline-flex; align-items: center; min-height: 38px; padding: 8px 12px; border: 1px solid var(--line); border-radius: 6px; background: var(--paper); color: var(--ink); font-weight: 800; text-decoration: none; box-shadow: 0 8px 20px rgba(0,0,0,.08); }}
    .toc-list {{ grid-template-columns: 1fr; }}
    .toc-level-3 {{ padding-left: 0; }}
    .path-flow {{ display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; margin: 20px 0 18px; counter-reset: path; }}
    .path-step {{ position: relative; min-height: 156px; padding: 18px 16px; border: 1px solid var(--line); border-radius: 8px; background: linear-gradient(180deg, #fffdf8 0%, #f3efe5 100%); box-shadow: inset 0 1px 0 rgba(255,255,255,.8); }}
    .path-step::before {{ counter-increment: path; content: counter(path); display: inline-grid; place-items: center; width: 28px; height: 28px; margin-bottom: 18px; border-radius: 50%; background: var(--accent); color: #fffdf8; font-size: 13px; font-weight: 900; }}
    .path-step:not(:last-child)::after {{ content: "→"; position: absolute; top: 22px; right: -14px; z-index: 2; color: var(--accent-2); font-weight: 900; font-size: 22px; }}
    .path-step h3 {{ margin: 0 0 8px; color: var(--heading); font-size: 22px; }}
    .path-step p {{ margin: 0; color: var(--muted); line-height: 1.55; }}
    .path-note {{ margin: 0 0 24px; color: var(--muted); }}
    .framework-shell {{ margin: 32px 0 14px; padding: 24px; border: 1px solid var(--line); border-radius: 20px; background:
      radial-gradient(circle at top left, rgba(29,111,114,.12), transparent 26%),
      radial-gradient(circle at bottom right, rgba(159,79,47,.14), transparent 30%),
      linear-gradient(180deg, #fffdf9 0%, #f3ede2 100%); }}
    .framework-shell > p {{ margin-top: 0; color: var(--muted); }}
    .framework-grid {{ display: grid; gap: 16px; }}
    .enemy-map {{ grid-template-columns: 1fr; }}
    .layer-card {{ position: relative; padding: 18px 18px 18px 24px; border: 1px solid var(--line); border-radius: 16px; background: rgba(255,255,255,.76); overflow: hidden; }}
    .layer-card::before {{ content: ""; position: absolute; inset: 0 auto 0 0; width: 8px; background: linear-gradient(180deg, var(--accent-2), var(--accent)); }}
    .layer-card:nth-child(2) {{ margin-left: 34px; }}
    .layer-card:nth-child(3) {{ margin-left: 68px; }}
    .layer-index {{ margin: 0 0 8px; color: var(--accent-2); font-size: 12px; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; }}
    .layer-card h3 {{ margin: 0 0 8px; font-size: 24px; }}
    .channel-flow {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin-top: 18px; }}
    .channel-step {{ position: relative; padding: 18px; border: 1px solid var(--line); border-radius: 18px; background: linear-gradient(180deg, rgba(255,255,255,.92), rgba(245,239,227,.92)); min-height: 216px; }}
    .channel-step:not(:last-child)::after {{ content: "→"; position: absolute; right: -14px; top: 24px; color: var(--accent-2); font-size: 24px; font-weight: 900; }}
    .channel-badge {{ display: inline-grid; place-items: center; width: 34px; height: 34px; border-radius: 50%; background: var(--accent); color: #fffdf8; font-weight: 900; }}
    .channel-step h3 {{ margin: 14px 0 4px; }}
    .channel-role {{ margin: 0 0 10px; color: var(--accent-2); font-weight: 800; }}
    .close-board {{ display: grid; grid-template-columns: 0.88fr 1.12fr; gap: 18px; margin-top: 18px; }}
    .tier-stack, .close-stack {{ display: grid; gap: 12px; }}
    .tier-card, .close-stack {{ padding: 0; }}
    .tier-card {{ padding: 16px; border-radius: 16px; border: 1px solid var(--line); background: rgba(255,255,255,.82); }}
    .tier-label {{ margin: 0 0 6px; font-size: 12px; font-weight: 900; letter-spacing: .08em; text-transform: uppercase; }}
    .tier-a .tier-label {{ color: #166d58; }}
    .tier-b .tier-label {{ color: #a66a1f; }}
    .tier-c .tier-label {{ color: #8c4f65; }}
    .tier-card h3 {{ margin: 0 0 8px; font-size: 22px; }}
    .close-stack {{ padding: 16px; border: 1px solid var(--line); border-radius: 18px; background: rgba(255,255,255,.82); }}
    .close-step {{ display: grid; grid-template-columns: 46px 1fr; gap: 12px; align-items: start; padding: 10px 0; border-top: 1px solid rgba(216,209,195,.75); }}
    .close-step:first-child {{ border-top: 0; padding-top: 0; }}
    .close-step span {{ display: inline-grid; place-items: center; width: 38px; height: 38px; border-radius: 12px; background: var(--accent-2); color: #fffdf8; font-weight: 900; }}
    .close-step p {{ margin: 4px 0 0; color: var(--muted); }}
    .evidence-shell {{ margin: 30px 0 10px; padding: 22px; border: 1px solid var(--line); border-radius: 16px; background: linear-gradient(180deg, #fffdf9 0%, #f5efe5 100%); }}
    .evidence-shell > p {{ margin-top: 0; color: var(--muted); }}
    .evidence-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; margin-top: 18px; }}
    .evidence-card {{ padding: 16px; border: 1px solid var(--line); border-radius: 14px; background: rgba(255, 253, 248, 0.88); box-shadow: inset 0 1px 0 rgba(255,255,255,.7); }}
    .evidence-card h3 {{ margin: 0 0 10px; }}
    .evidence-card img {{ display: block; width: 100%; height: auto; border: 1px solid var(--line); border-radius: 12px; background: #fff; box-shadow: 0 16px 38px rgba(0,0,0,.08); }}
    .evidence-card figcaption {{ margin-top: 10px; color: var(--muted); font-size: 14px; }}
    .signal-list {{ margin: 14px 0 0; padding-left: 1.1rem; }}
    .signal-list li strong {{ color: var(--heading); }}
    .insight-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin: 18px 0 10px; }}
    .insight-card {{ padding: 16px; border: 1px solid var(--line); border-radius: 8px; background: #fffaf2; }}
    .insight-card h3 {{ margin-top: 0; }}
    .insight-tag {{ margin: 0 0 8px; color: var(--accent-2); font-size: 13px; font-weight: 800; text-transform: uppercase; letter-spacing: .04em; }}
    @media (max-width: 900px) {{ .path-flow, .channel-flow, .close-board {{ grid-template-columns: 1fr; }} .path-step {{ min-height: auto; }} .path-step:not(:last-child)::after, .channel-step:not(:last-child)::after {{ content: "↓"; top: auto; right: 18px; bottom: -22px; }} .evidence-grid, .insight-grid {{ grid-template-columns: 1fr; }} .layer-card:nth-child(2), .layer-card:nth-child(3) {{ margin-left: 0; }} }}
    @media (max-width: 680px) {{ .home-button {{ position: sticky; top: 8px; margin: 8px 0 0 12px; }} }}
  </style>
</head>
<body>
  <a class="home-button" href="./transcript/">完整逐字稿</a>
  <header class="hero">
    <div class="hero-inner">
      <p class="eyebrow">2026-06-15 · EE 商業拆解 · 內部錄音</p>
      <h1>{html.escape(PAGE_TITLE)}</h1>
      <p class="summary">{html.escape(PAGE_DESCRIPTION)}</p>
    </div>
  </header>
  <nav class="toc-wrap" aria-label="頁面目錄">
    <p class="toc-title">章節導讀</p>
    <div class="toc-list">
      {toc_items}
    </div>
  </nav>
  <main>
    <article>
      <h1>{html.escape(PAGE_TITLE)}</h1>
      <blockquote>本頁是整理版；完整逐字稿已整理成時間軸與章節錨點。章節導讀可直接跳到完整逐字稿對應段落。</blockquote>

      <h2 id="一句話總結">一句話總結</h2>
      <p>{html.escape(SUMMARY_ONE_LINER)}</p>

      <h2 id="章節導讀">章節導讀</h2>
      <ul>
        {guide_items}
      </ul>

      <h2 id="重點摘錄">重點摘錄</h2>
      <ul>
        {key_points}
      </ul>

      <h2 id="社群成交流程">EE 拆的社群成交流程</h2>
      <div class="path-flow" aria-label="從案例到成交的社群流程">
        <section class="path-step">
          <h3>案例</h3>
          <p>先用名片、品牌頁或人設案例，拆出受眾會自動腦補什麼故事。</p>
        </section>
        <section class="path-step">
          <h3>敵人</h3>
          <p>設計值得被共同討厭的敵人，讓加入不再只是買產品，而是站到某一邊。</p>
        </section>
        <section class="path-step">
          <h3>身份</h3>
          <p>把對抗從外部敵人一路推到身份升級，讓人想離開原本不想待著的自己。</p>
        </section>
        <section class="path-step">
          <h3>陪伴</h3>
          <p>用貼文調頻、用限動陪伴，讓價值觀從看懂變成想行動。</p>
        </section>
        <section class="path-step">
          <h3>買單</h3>
          <p>把人導進 LINE 群做低門檻買單與服從性測試，再自然往成交推進。</p>
        </section>
      </div>
      <p class="path-note">EE 在這場裡最常回到的不是產品配方，而是「你怎麼讓人先覺得自己應該站進來」。一旦共同敵人、身份想像和陪伴感都到位，成交就會開始像投票，而不是被推銷。</p>

      <h2 id="敵人層次圖">敵人層次圖</h2>
      <div class="framework-shell">
        <p>EE 這場最值得畫出來的一個框架，是「敵人不是只有一層」。很多人只會停在外部壞人，但真正能推動成交的是一路推到身份焦慮。</p>
        <div class="framework-grid enemy-map">
          {enemy_layers}
        </div>
      </div>

      <h2 id="Carol名片拆解">Carol 名片 / Bio 拆解</h2>
      <div class="evidence-shell">
        <p>這兩張不是單純素材補圖，而是 EE 開場用來做「案例顯微鏡」的核心證據。下面直接放你提供的原圖，並把錄音裡真正值得看的訊號整理在圖片下方。</p>
      <div class="evidence-grid">
          <section class="evidence-card">
            <h3>名片版：第一眼就讓人知道她是誰、走過什麼、能帶你去哪裡</h3>
            <figure>
              <img src="./assets/Carol-bio.jpg" alt="Carol 的名片貼文原圖，包含單親媽媽、孵化過千網紅、協助女性實現數位游牧生活等訊息。">
              <figcaption>直接使用你提供的原圖。EE 開場會拆的不是美編，而是這張圖裡用什麼語句讓人快速代入與信任。</figcaption>
            </figure>
            <ul class="signal-list">
              {card_signal_points}
            </ul>
          </section>
          <section class="evidence-card">
            <h3>Bio 版：把頭銜、成績、方法與 CTA 串成一條「我可以帶你翻身」的敘事</h3>
            <figure>
              <img src="./assets/Carol-bio-ig.jpg" alt="Carol 的 IG Bio 原圖，包含商業導航教練、個人品牌、七位數收入、八位數變現與 DM CTA。">
              <figcaption>直接使用你提供的原圖。這張最強的地方不是資訊很多，而是每一句都在幫同一件事服務：把她定位成能帶人突破的人。</figcaption>
            </figure>
            <ul class="signal-list">
              {bio_signal_points}
            </ul>
          </section>
        </div>
      </div>

      <h2 id="內容分工漏斗">內容分工漏斗</h2>
      <div class="framework-shell">
        <p>這不是單一平台教學，而是一條很清楚的內容管線。貼文、限動、LINE 群、成交，每一層都有不同任務，混在一起做反而會失焦。</p>
        <div class="channel-flow">
          {channel_steps}
        </div>
      </div>

      <h2 id="信任與成交">信任分級與假設成交流程</h2>
      <div class="framework-shell">
        <p>後段兩個框架其實是連在一起的：先分辨誰值得投入，再用場景把對方往未來拉。左邊是該花多少力氣，右邊是怎麼把成交變成順勢發生。</p>
        <div class="close-board">
          <div class="tier-stack">
            {trust_tiers}
          </div>
          <div class="close-stack">
            {close_steps}
          </div>
        </div>
      </div>

      <h2 id="工作坊脈絡">工作坊脈絡</h2>
      <div class="insight-grid">
        {section_cards}
      </div>

      <h2 id="可直接帶走的做法">可直接帶走的做法</h2>
      <ul>
        {action_points}
      </ul>

      <h2 id="簡短逐字稿">簡短逐字稿</h2>
      {quote_items}

      <p><a class="button primary" href="./transcript/">查看完整逐字稿</a></p>
    </article>
  </main>
  <footer class="footer">Jarvis transcript draft · EE 商業拆解獨立站</footer>
</body>
</html>
"""


def render_transcript_page(rows: list[dict[str, object]], sections: list[dict[str, object]]) -> str:
    toc_items = "\n".join(
        f'<a href="#{html.escape(str(section["anchor_id"]))}">{html.escape(str(section["anchor_time"]))}｜{html.escape(str(section["title"]))}</a>'
        for section in sections
    )
    transcript_rows = "\n".join(
        f'<section class="transcript-row" id="{html.escape(str(row["id"]))}"><time>{html.escape(str(row["time"]))}</time><strong class="speaker">{html.escape(str(row["speaker"]))}</strong><p>{html.escape(str(row["text"]))}</p></section>'
        for row in rows
    )
    return f"""<!doctype html>
<html lang="zh-Hant">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(PAGE_TITLE)}完整逐字稿</title>
  <meta name="description" content="{html.escape(PAGE_DESCRIPTION)}">
  <link rel="stylesheet" href="../styles.css">
  <style>
    html {{ scroll-behavior: smooth; }}
    .home-button {{ position: fixed; top: 14px; left: 14px; z-index: 10; display: inline-flex; align-items: center; min-height: 38px; padding: 8px 12px; border: 1px solid var(--line); border-radius: 6px; background: var(--paper); color: var(--ink); font-weight: 800; text-decoration: none; box-shadow: 0 8px 20px rgba(0,0,0,.08); }}
    .article {{ max-width: 980px; padding: 64px 0 72px; }}
    .article h1 {{ font-size: clamp(34px, 5vw, 62px); }}
    .article h2 {{ margin-top: 38px; color: var(--red); }}
    .article p, .article li {{ color: var(--ink); }}
    .note {{ padding: 16px 18px; border: 1px solid var(--line); border-radius: 8px; background: var(--soft-gold); color: #614615; }}
    .transcript-toc {{ margin: 28px 0 34px; padding: 18px; border: 1px solid var(--line); border-radius: 8px; background: #fffdf8; }}
    .transcript-toc h2 {{ margin-top: 0; }}
    .toc-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }}
    .toc-grid a {{ display: block; padding: 10px 12px; border: 1px solid var(--line); border-radius: 6px; color: var(--ink); text-decoration: none; background: var(--paper); font-weight: 800; }}
    .toc-grid a:hover, .toc-grid a.is-active {{ border-color: var(--red); color: var(--red); background: #fff4ed; }}
    .transcript-row {{ display: grid; grid-template-columns: 92px 110px 1fr; gap: 16px; padding: 14px 0; border-top: 1px solid var(--line); scroll-margin-top: 76px; }}
    .transcript-row:target, .transcript-row.is-current {{ border-color: var(--red); outline: 2px solid rgba(171, 65, 43, .26); outline-offset: 4px; background: #fff8ef; }}
    .transcript-row time {{ color: var(--green); font-weight: 900; }}
    .speaker {{ color: var(--red); font-weight: 900; }}
    .transcript-row p {{ margin: 0; }}
    .reader-tools {{ position: fixed; right: 18px; bottom: 18px; z-index: 12; display: grid; gap: 8px; width: min(360px, calc(100vw - 36px)); }}
    .current-marker, .back-to-toc {{ border: 1px solid var(--line); border-radius: 8px; background: var(--paper); box-shadow: 0 10px 28px rgba(0,0,0,.12); }}
    .current-marker {{ padding: 10px 12px; color: var(--ink); font-size: 14px; line-height: 1.45; }}
    .current-marker strong {{ display: block; color: var(--red); font-size: 13px; }}
    .back-to-toc {{ display: inline-flex; justify-content: center; padding: 10px 12px; color: var(--ink); font-weight: 900; text-decoration: none; }}
    .back-to-toc:hover {{ color: var(--red); border-color: var(--red); }}
    @media (max-width: 720px) {{ .home-button {{ position: sticky; top: 8px; margin: 8px 0 0 12px; }} .article {{ padding-top: 28px; }} .toc-grid {{ grid-template-columns: 1fr; }} .transcript-row {{ grid-template-columns: 1fr; gap: 4px; }} .reader-tools {{ right: 10px; bottom: 10px; width: calc(100vw - 20px); }} }}
  </style>
</head>
<body>
  <a class="home-button" href="../">回整理版</a>
  <main class="shell article" id="transcript-top">
    <p class="kicker">2026-06-15 · EE 商業拆解 · 內部錄音</p>
    <h1>{html.escape(PAGE_TITLE)}完整逐字稿</h1>
    <p class="lead">以本機 Whisper 轉錄結果整理，保留案例拆解、社群設計與成交示範的原始時間軸。</p>
    <p class="note">{html.escape(TRANSCRIPT_NOTE)}</p>
    <nav class="transcript-toc" id="transcript-toc" aria-label="逐字稿目錄">
      <h2>逐字稿目錄</h2>
      <div class="toc-grid">
        {toc_items}
      </div>
    </nav>
    <h2 id="transcript-body">逐字稿</h2>
    {transcript_rows}
  </main>
  <div class="reader-tools" aria-label="閱讀輔助">
    <div class="current-marker" id="current-marker" aria-live="polite">
      <strong>目前段落</strong>
      <span>{html.escape(str(sections[0]["anchor_time"]))}｜{html.escape(str(sections[0]["title"]))}</span>
    </div>
    <a class="back-to-toc" href="#transcript-toc">回逐字稿目錄</a>
  </div>
  <script>
    (() => {{
      const rows = Array.from(document.querySelectorAll('.transcript-row'));
      const tocLinks = Array.from(document.querySelectorAll('.toc-grid a'));
      const markerText = document.querySelector('#current-marker span');
      const chapters = tocLinks
        .map((link) => {{
          const target = document.querySelector(link.getAttribute('href'));
          return target ? {{ link, target, title: link.textContent.trim() }} : null;
        }})
        .filter(Boolean);

      function chapterFor(row) {{
        let current = chapters[0];
        for (const chapter of chapters) {{
          if (chapter.target.offsetTop <= row.offsetTop + 2) current = chapter;
        }}
        return current;
      }}

      function setCurrent(row) {{
        if (!row) return;
        rows.forEach((item) => item.classList.toggle('is-current', item === row));
        const chapter = chapterFor(row);
        tocLinks.forEach((link) => link.classList.toggle('is-active', chapter && link === chapter.link));
        const time = row.querySelector('time')?.textContent.trim() || '';
        const speaker = row.querySelector('.speaker')?.textContent.trim() || '';
        markerText.textContent = `${{time}}｜${{speaker}}｜${{chapter ? chapter.title.replace(/^[^｜]+｜/, '') : '逐字稿'}}`;
      }}

      const observer = new IntersectionObserver((entries) => {{
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible[0]) setCurrent(visible[0].target);
      }}, {{ rootMargin: '-18% 0px -70% 0px', threshold: [0, 0.2, 0.6] }});

      rows.forEach((row) => observer.observe(row));
      window.addEventListener('hashchange', () => setCurrent(document.querySelector(location.hash)));
      setCurrent(document.querySelector(location.hash) || rows[0]);
    }})();
  </script>
</body>
</html>
"""


def main() -> None:
    TRANSCRIPT_DIR.mkdir(parents=True, exist_ok=True)

    segments = load_segments()
    rows = merge_segments(segments)
    sections = assign_section_anchors(rows)

    HOME_PAGE.write_text(render_event_page(sections), encoding="utf-8")
    (TRANSCRIPT_DIR / "index.html").write_text(render_transcript_page(rows, sections), encoding="utf-8")


if __name__ == "__main__":
    main()
