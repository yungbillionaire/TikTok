import streamlit as st
import asyncio
from playwright.async_api import async_playwright, TimeoutError as PWTimeout
import random
import os
import sys
import subprocess

# --- Force install Playwright on first run in cloud environments ---
if not os.path.exists("/home/adminuser/.cache/ms-playwright"):
    try:
        st.info("Installing Playwright + Chromium (one-time setup, may take 1–3 minutes)...")
        subprocess.run([sys.executable, "-m", "pip", "install", "playwright"], check=True, capture_output=True)
        subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=True, capture_output=True)
        subprocess.run([sys.executable, "-m", "playwright", "install-deps"], check=True, capture_output=True)
        st.success("Playwright installed successfully!")
    except Exception as install_err:
        st.error(f"Playwright install failed: {str(install_err)}\nTry redeploying or use a VPS instead.")

# Nice dark theme
st.set_page_config(page_title="TikTok Auto-Follow Dashboard", layout="wide", page_icon="🚀")

# Custom CSS
st.markdown("""
    <style>
    .stApp { background-color: #0E1117; color: #FAFAFA; }
    .stButton>button { background-color: #FF4B4B; color: white; border: none; }
    .stTextInput>div>div>input, .stTextArea>div>div>textarea { background-color: #262730; color: white; }
    </style>
""", unsafe_allow_html=True)

st.title("TikTok Auto-Follow Dashboard 2026")
st.caption("Multi-user • Proxy support • Automated batches. Use burners & proxies only.")

# Sidebar settings
with st.sidebar:
    st.header("Safety Settings")
    max_follows = st.slider("Max follows this run", 5, 50, 20, help="Keep under 30/day per account")
    delay_min = st.slider("Min delay (sec)", 10, 30, 12)
    delay_max = st.slider("Max delay (sec)", 20, 60, 28)
    st.info("Longer delays = lower ban risk")

# Main inputs
col1, col2 = st.columns([3, 2])

with col1:
    email = st.text_input("TikTok Email / Username", placeholder="burner@gmail.com")
    password = st.text_input("Password", type="password")
    usernames_text = st.text_area("Usernames (one per line, no @)", height=180,
                                  placeholder="user1\nviralpage\nexample2")

with col2:
    proxy_server = st.text_input("Proxy (optional)", placeholder="http://user:pass@ip:port or socks5://...")
    st.caption("Residential proxies recommended. Leave blank = your IP (risky)")

run_button = st.button("🚀 START AUTO-FOLLOW BATCH", type="primary", use_container_width=True)

# Log & progress
log_box = st.container()
progress_bar = st.progress(0)
status = st.empty()

if run_button:
    if not email or not password or not usernames_text.strip():
        st.error("Email, password and usernames required.")
    else:
        usernames = [u.strip() for u in usernames_text.split('\n') if u.strip()]
        usernames = usernames[:max_follows]

        proxy = None
        if proxy_server.strip():
            proxy = {"server": proxy_server.strip()}

        status.info("Launching headless browser...")

        async def run_follow():
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True, proxy=proxy)
                context = await browser.new_context(
                    viewport={'width': 390, 'height': 844},
                    user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1',
                    locale="en-US"
                )
                page = await context.new_page()

                # Login
                await page.goto("https://www.tiktok.com/login")
                await page.wait_for_load_state("networkidle")

                try:
                    await page.click("text=Use phone / email / username", timeout=12000)
                    await page.click("text=Log in with email or username", timeout=8000)
                except:
                    pass

                await page.fill("input[name='username']", email)
                await page.fill("input[name='password']", password)
                await page.click("button[type='submit']")

                await asyncio.sleep(25)  # time for captcha / 2FA / approval

                followed = 0
                for i, user in enumerate(usernames):
                    try:
                        await page.goto(f"https://www.tiktok.com/@{user}")
                        await page.wait_for_load_state("networkidle", timeout=15000)

                        btn = page.locator("button:has-text('Follow')").first
                        if await btn.is_visible(timeout=8000):
                            await btn.click()
                            log_box.success(f"✅ Followed @{user}")
                            followed += 1
                        else:
                            log_box.info(f"ℹ️ Already following @{user}")

                    except Exception as e:
                        log_box.error(f"❌ @{user}: {str(e)}")

                    progress = (i + 1) / len(usernames)
                    progress_bar.progress(progress)

                    await asyncio.sleep(random.uniform(delay_min, delay_max))

                await browser.close()
                return followed

        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            count = loop.run_until_complete(run_follow())
            status.success(f"Done! Followed {count} accounts successfully.")
        except Exception as e:
            status.error(f"Run failed: {str(e)}\nTry proxy, slower delays, or redeploy.")