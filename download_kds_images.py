import os
import time
import requests
from io import BytesIO
from urllib.parse import urljoin
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from PIL import Image

# ========== 配置 ==========
URL = "https://club.kdslife.com/new/thread/detail?tid=11505499&page=1"
SAVE_DIR = "./kds_images"
MIN_WIDTH, MIN_HEIGHT = 300, 300  # 最小分辨率要求
# =========================

os.makedirs(SAVE_DIR, exist_ok=True)

# 设置无头浏览器
chrome_options = Options()
chrome_options.add_argument("--headless")  # 运行时不显示浏览器界面
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--window-size=1920,1080")

print("🚀 正在启动浏览器并加载页面...")

# 使用webdriver-manager自动管理ChromeDriver
service = ChromeService(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=chrome_options)

try:
    driver.get(URL)
    # 等待至少一个图片出现（最多15秒）
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "#root img"))
        )
        print("✅ 页面内容已加载")
    except:
        print("⚠️ 等待超时，继续尝试解析...")

    # 滚动触发懒加载
    for _ in range(3):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)

    soup_content = driver.page_source
finally:
    driver.quit()

# 解析图片
soup = BeautifulSoup(soup_content, 'html.parser')
img_tags = soup.find_all('img')
print(f"🔍 共找到 {len(img_tags)} 个 <img> 标签")

downloaded = 0
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'
}

for i, img in enumerate(img_tags):
    src = img.get('src') or img.get('data-src') or img.get('data-original')
    if not src or src.startswith(('data:', 'javascript:', '#', 'mailto:')):
        continue

    img_url = urljoin(URL, src)

    try:
        # 下载图片到内存
        response = requests.get(img_url, headers=headers, timeout=10)
        response.raise_for_status()
        image_data = response.content

        # 使用 Pillow 打开并获取尺寸
        with Image.open(BytesIO(image_data)) as img_obj:
            width, height = img_obj.size

        # 判断是否满足分辨率要求
        if width >= MIN_WIDTH and height >= MIN_HEIGHT:
            # 确定文件扩展名
            ext = '.jpg'
            content_type = response.headers.get('content-type', '').lower()
            if 'png' in content_type:
                ext = '.png'
            elif 'gif' in content_type:
                ext = '.gif'
            elif 'webp' in content_type:
                ext = '.webp'

            filename = f"image_{i:03d}{ext}"
            filepath = os.path.join(SAVE_DIR, filename)

            # 避免覆盖
            counter = 1
            orig_path = filepath
            while os.path.exists(filepath):
                name, e = os.path.splitext(orig_path)
                filepath = f"{name}_{counter}{e}"
                counter += 1

            # 保存到磁盘
            with open(filepath, 'wb') as f:
                f.write(image_data)
            print(f"✅ 保存 ({width}x{height}): {filepath}")
            downloaded += 1
        else:
            print(f"🗑️  跳过 ({width}x{height}) < {MIN_WIDTH}x{MIN_HEIGHT}: {img_url}")

    except Exception as e:
        print(f"❌ 处理失败 ({img_url}): {e}")

print(f"\n🎉 共成功保存 {downloaded} 张 ≥{MIN_WIDTH}×{MIN_HEIGHT} 的图片到 '{os.path.abspath(SAVE_DIR)}'")
