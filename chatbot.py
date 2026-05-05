import html as _html
import streamlit as st
from agent import get_agent_response


# ── State ─────────────────────────────────────────────────────────────────────

def init_chat_state():
    for key, default in [
        ("chat_open", False),
        ("chat_fullscreen", False),
        ("messages", []),
        ("pending_response", False),
        ("selected_text", None),
    ]:
        if key not in st.session_state:
            st.session_state[key] = default


def _handle_params():
    params = st.query_params
    if "sel" in params:
        st.session_state.selected_text = params["sel"]
        st.session_state.chat_open = True
        st.query_params.clear()


# ── Message bubbles ───────────────────────────────────────────────────────────

def _user_bubble(content: str) -> str:
    safe = _html.escape(content)
    return f"""
    <div style="display:flex;justify-content:flex-end;margin:10px 0;">
        <div style="background:#2a2d3e;color:#e2e4f0;padding:9px 14px;
                    border-radius:16px 16px 3px 16px;max-width:84%;
                    font-size:13.5px;line-height:1.6;word-break:break-word;">
            {safe}
        </div>
    </div>"""


def _assistant_bubble(content: str, cursor: bool = False) -> str:
    safe = _html.escape(content)
    tail = '<span style="opacity:0.7;">▌</span>' if cursor else ""
    return f"""
    <div style="display:flex;gap:9px;margin:10px 0;align-items:flex-start;">
        <div style="width:24px;height:24px;border-radius:50%;flex-shrink:0;
                    background:linear-gradient(135deg,#667eea,#764ba2);
                    display:flex;align-items:center;justify-content:center;
                    font-size:11px;margin-top:2px;color:white;">✦</div>
        <div style="color:#e2e4f0;font-size:13.5px;line-height:1.6;
                    max-width:84%;word-break:break-word;padding-top:2px;
                    white-space:pre-wrap;">{safe}{tail}</div>
    </div>"""


# ── Selection tooltip JS ──────────────────────────────────────────────────────

def _inject_selection_js():
    st.markdown("""
    <script>
    (function() {
        if (window._selTooltipReady) return;
        window._selTooltipReady = true;
        const tip = document.createElement('div');
        tip.style.cssText = [
            'position:fixed','background:#1e1e2e','color:#cdd6f4',
            'padding:6px 14px','border-radius:8px','font-size:13px',
            'font-family:sans-serif','cursor:pointer','z-index:999999',
            'display:none','border:1px solid rgba(99,102,241,0.5)',
            'box-shadow:0 4px 16px rgba(0,0,0,0.5)',
            'white-space:nowrap','user-select:none',
        ].join(';');
        tip.textContent = '💬 Ask about this';
        document.body.appendChild(tip);
        let pendingSel = '';
        document.addEventListener('mouseup', function(e) {
            if (tip.contains(e.target)) return;
            setTimeout(function() {
                const sel = window.getSelection().toString().trim();
                if (sel.length > 5) {
                    pendingSel = sel;
                    tip.style.left = Math.min(e.clientX - 70, window.innerWidth - 210) + 'px';
                    tip.style.top  = Math.max(e.clientY - 48, 8) + 'px';
                    tip.style.display = 'block';
                } else { tip.style.display = 'none'; }
            }, 30);
        });
        document.addEventListener('mousedown', function(e) {
            if (!tip.contains(e.target)) tip.style.display = 'none';
        });
        tip.addEventListener('click', function(e) {
            e.stopPropagation();
            if (!pendingSel) return;
            tip.style.display = 'none';
            const url = new URL(window.location.href);
            url.searchParams.set('sel', pendingSel.substring(0, 600));
            window.location.href = url.toString();
        });
    })();
    </script>
    """, unsafe_allow_html=True)


# ── FAB ───────────────────────────────────────────────────────────────────────

def _render_fab():
    icon = "✕" if st.session_state.chat_open else "💬"

    # Visual button — pure HTML with inline fixed position, always shows correctly.
    st.markdown(f"""
    <style>
    .chat-fab-visual {{
        position: fixed;
        bottom: 28px;
        right: 28px;
        width: 60px;
        height: 60px;
        border-radius: 50%;
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 40%, #0f3460 100%);
        color: white;
        font-size: 26px;
        border: 1.5px solid rgba(255,255,255,0.15);
        z-index: 99998;
        pointer-events: none;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow:
            0 0 0 4px rgba(99,102,241,0.15),
            0 8px 24px rgba(0,0,0,0.5),
            0 0 20px rgba(99,102,241,0.3);
        animation: fab-pulse 3s ease-in-out infinite;
    }}
    @keyframes fab-pulse {{
        0%,100% {{ box-shadow: 0 0 0 4px rgba(99,102,241,0.15), 0 8px 24px rgba(0,0,0,0.5), 0 0 20px rgba(99,102,241,0.3); }}
        50%      {{ box-shadow: 0 0 0 7px rgba(99,102,241,0.08), 0 8px 24px rgba(0,0,0,0.5), 0 0 35px rgba(99,102,241,0.5); }}
    }}
    /* Transparent clickable Streamlit button sits on top */
    [data-testid="stVerticalBlock"] [data-testid="stVerticalBlock"] [data-testid="stVerticalBlock"]:has(#fab-hit-area) {{
        position: fixed !important;
        bottom: 28px !important;
        right: 28px !important;
        width: 60px !important;
        height: 60px !important;
        z-index: 99999 !important;
        background: transparent !important;
        padding: 0 !important;
        box-shadow: none !important;
    }}
    [data-testid="stVerticalBlock"] [data-testid="stVerticalBlock"] [data-testid="stVerticalBlock"]:has(#fab-hit-area) button {{
        width: 60px !important;
        height: 60px !important;
        border-radius: 50% !important;
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: transparent !important;
        cursor: pointer !important;
        font-size: 0 !important;
    }}
    #fab-hit-area {{ display: none; }}
    </style>
    <div class="chat-fab-visual">{icon}</div>
    """, unsafe_allow_html=True)

    # Invisible Streamlit button on top — same position via CSS, handles the click.
    with st.container():
        st.markdown('<span id="fab-hit-area"></span>', unsafe_allow_html=True)
        if st.button(icon, key="__fab__"):
            st.session_state.chat_open = not st.session_state.chat_open
            if not st.session_state.chat_open:
                st.session_state.chat_fullscreen = False
            st.rerun(scope="fragment")


# ── Panel ────────────────────────────────────────────────────────────────────

def _render_panel():
    width = "100vw" if st.session_state.chat_fullscreen else "50vw"

    # 3 levels: main stVB → fragment stVB → our st.container() stVB
    st.markdown(f"""
    <style>
    [data-testid="stVerticalBlock"] [data-testid="stVerticalBlock"] [data-testid="stVerticalBlock"]:has(#panel-marker) {{
        position: fixed !important;
        bottom: 96px !important;
        right: 24px !important;
        top: unset !important;
        left: unset !important;
        width: {width} !important;
        max-height: 70vh !important;
        height: unset !important;
        background: rgba(14,17,23,0.2) !important;
        backdrop-filter: blur(14px) !important;
        -webkit-backdrop-filter: blur(14px) !important;
        z-index: 9998 !important;
        overflow-y: auto !important;
        box-shadow: 0 8px 40px rgba(0,0,0,0.55) !important;
        padding: 1rem 1.25rem 0.5rem 1.25rem !important;
        border-radius: 16px !important;
        border: 1px solid rgba(255,255,255,0.08) !important;
    }}
    [data-testid="stVerticalBlock"] [data-testid="stVerticalBlock"] [data-testid="stVerticalBlock"]:has(#panel-marker)
        [data-testid="stVerticalBlockBorderWrapper"] {{
        border: none !important;
        background: transparent !important;
    }}
    #panel-marker {{ display:none; height:0; margin:0; padding:0; }}
    </style>
    """, unsafe_allow_html=True)

    with st.container():
        st.markdown('<span id="panel-marker"></span>', unsafe_allow_html=True)

        with st.container(height=300):
            if not st.session_state.messages and not st.session_state.pending_response:
                st.markdown(
                    "<p style='color:#666;font-style:italic;font-size:13px;"
                    "text-align:center;padding-top:8px;'>Ask me anything.</p>",
                    unsafe_allow_html=True,
                )
            for msg in st.session_state.messages:
                if msg["role"] == "user":
                    st.markdown(_user_bubble(msg["content"]), unsafe_allow_html=True)
                else:
                    st.markdown(_assistant_bubble(msg["content"]), unsafe_allow_html=True)

            if st.session_state.pending_response:
                st.session_state.pending_response = False
                placeholder = st.empty()
                full_reply = ""
                agent_messages = [
                    {"role": m["role"], "content": m.get("agent_content", m["content"])}
                    for m in st.session_state.messages
                ]
                page_context = st.session_state.get("chat_context", {})
                try:
                    for chunk in get_agent_response(agent_messages, context=page_context):
                        full_reply += chunk
                        placeholder.markdown(
                            _assistant_bubble(full_reply, cursor=True),
                            unsafe_allow_html=True,
                        )
                    placeholder.markdown(_assistant_bubble(full_reply), unsafe_allow_html=True)
                except Exception as exc:
                    full_reply = f"⚠️ Error: {exc}"
                    placeholder.markdown(_assistant_bubble(full_reply), unsafe_allow_html=True)

                st.session_state.messages.append({"role": "assistant", "content": full_reply})
                st.rerun(scope="fragment")

        if prompt := st.chat_input("Type your message…", key="__chat_input__"):
            st.session_state.messages.append({"role": "user", "content": prompt})
            st.session_state.pending_response = True
            st.rerun(scope="fragment")


# ── Entry point ───────────────────────────────────────────────────────────────

@st.fragment
def _chatbot_fragment():
    _render_fab()
    if st.session_state.chat_open:
        _render_panel()


def render_chatbot():
    init_chat_state()
    _handle_params()
    _inject_selection_js()
    _chatbot_fragment()
