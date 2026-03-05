import streamlit as st
import asyncio
from playwright.async_api import async_playwright, TimeoutError as PWTimeout
import random
import os

# Nice dark theme
st.set_page_config(page_title="TikTok Auto-Follow Dashboard", layout="wide", page_icon="🚀")

# Custom CSS for better look
st.markdown("""
    <style>
    .stApp { background-color: #0E1117; color: #FAFAFA; }
    .stButton>button { background-color: #FF4B4B; color: white; border: none; }
    .stTextInput>div>div>input { background-color: #262730; color: white; }
    .stTextArea>div>div>textarea { background-color: #262730; color: white; }
    </style>
""", unsafe_allow_html=True)

st.title("TikTok Auto-Follow Dashboard 2026")
st.caption("Paste usernames, add proxy if you have one, start batch. Use responsibly – TikTok bans fast.")

# Sidebar settings
with st.sidebar:
    st.header("Settings")
    max_follows = st.slider("Max follows this run", 5, 50, 20, help="Stay under 30/day to avoid bans")
    delay_min = st.slider("Min delay (seconds)", 10, 30, 12)
    delay_max = st.slider("Max delay (seconds)", 20, 60, 28)
    st.info("Higher delays = safer but slower")

# Main inputs
col1, col2 = st.columns([3, 2])

with col1:
    email = st.text_input("TikTok Email / Username", placeholder="yourburner@gmail.com")
    password = st.text_input("Password", type="password")
    usernames_text = st.text_area("Usernames to follow (one per line, no @)", height=180,
                                  placeholder="exampleuser1\nexampleuser2\nviralcreator3")

with col2:
    proxy_server = st.text_input("Proxy (optional)", placeholder="http://user:pass@ip:port or socks5://...")
    st.markdown("**Proxy tips**")
    st.caption("- Residential proxies work best\n- Format: http://user:pass@ip:port\n- Leave blank for no proxy")

run_button = st.button("🚀 START AUTO-FOLLOW BATCH", type="primary", use_container_width=True)

# Log & progress area
log_box = st.container()
progress_bar = st.progress(0)
status = st.empty()

if run_button:
    if not email or not password or not usernames_text.strip():
        st.error("Email, password and at least one username required.")
    else:
        usernames = [u.strip() for u in usernames_text.split('\n') if u.strip()]
        usernames = usernames[:max_follows]

        proxy = None
        if proxy_server.strip():
            proxy = {"server": proxy_server.strip()}

        status.info("Starting browser... (first run downloads ~300MB Chromium – be patient)")

        async def automation():
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True, proxy=proxy)
                context = await browser.new_context(
                    viewport={'width': 390, 'height': 844},
                    user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1',
                )
                page = await context.new_page()

                # Login
                await page.goto("https://www.tiktok.com/login")
                await page.wait_for_load_state("networkidle")

                try:
                    await page.click("text=Use phone / email / username", timeout=10000)
                    await page.click("text=Log in with email or username", timeout=8000)
                except:
                    pass

                await page.fill("input[name='username']", email)
                await page.fill("input[name='password']", password)
                await page.click("button[type='submit']")

                # Give time for manual captcha / 2FA if needed
                await asyncio.sleep(25)  # adjust if you need more time

                followed_count = 0
                for i, username in enumerate(usernames):
                    try:
                        await page.goto(f"https://www.tiktok.com/@{username}")
                        await page.wait_for_load_state("networkidle", timeout=15000)

                        follow_btn = page.locator("button:has-text('Follow')").first
                        if await follow_btn.is_visible(timeout=8000):
                            await follow_btn.click()
                            log_box.success(f"Followed @{username}")
                            followed_count += 1
                        else:
                            log_box.info(f"Already following or no button @{username}")

                    except Exception as e:
                        log_box.error(f"Failed @{username}: {str(e)}")

                    progress = (i + 1) / len(usernames)
                    progress_bar.progress(progress)

                    await asyncio.sleep(random.uniform(delay_min, delay_max))

                await browser.close()
                return followed_count

        # Run the async function
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            total_followed = loop.run_until_complete(automation())
            status.success(f"Batch finished! Successfully followed {total_followed} accounts.")
        except Exception as e:
            status.error(f"Critical error: {str(e)}\nTry again with different proxy or slower settings.")

st.divider()
st.caption("⚠️ TikTok detects automation. Use fresh accounts, residential proxies, never exceed 30–40 follows/day per account. For educational/survival use only.")