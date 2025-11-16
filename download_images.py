import os
import requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup


def download_images_from_url(url, save_dir):
    """
    从指定 URL 下载所有图片并保存到本地目录。

    :param url: 要抓取的网页地址
    :param save_dir: 图片保存的本地目录路径
    """
    # 创建保存目录（如果不存在）
    os.makedirs(save_dir, exist_ok=True)

    # 获取网页内容
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0 Safari/537.36'
        }
        response = requests.get(url, headers=headers)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"❌ 无法获取网页内容: {e}")
        return

    # 解析 HTML
    soup = BeautifulSoup(response.text, 'html.parser')
    img_tags = soup.find_all('img')

    if not img_tags:
        print("⚠️ 未在页面中找到任何 <img> 标签。")
        return

    downloaded = 0
    for i, img in enumerate(img_tags):
        img_url = img.get('src') or img.get('data-src')  # 支持懒加载常见属性
        if not img_url:
            continue

        # 转换为绝对 URL
        img_url = urljoin(url, img_url)

        # 过滤掉 data URI（如 base64 图片）
        if img_url.startswith('data:'):
            continue

        # 获取文件名
        parsed_url = urlparse(img_url)
        filename = os.path.basename(parsed_url.path)
        if not filename or '.' not in filename:
            # 如果没有有效文件名，生成一个
            ext = '.jpg'  # 默认扩展名
            content_type = ''
            try:
                head_resp = requests.head(img_url, headers=headers)
                content_type = head_resp.headers.get('content-type', '')
            except:
                pass
            if 'png' in content_type:
                ext = '.png'
            elif 'gif' in content_type:
                ext = '.gif'
            elif 'jpeg' in content_type or 'jpg' in content_type:
                ext = '.jpg'
            filename = f"image_{i}{ext}"

        filepath = os.path.join(save_dir, filename)

        # 防止重复下载同名文件
        counter = 1
        original_filepath = filepath
        while os.path.exists(filepath):
            name, ext = os.path.splitext(original_filepath)
            filepath = f"{name}_{counter}{ext}"
            counter += 1

        # 下载图片
        try:
            img_data = requests.get(img_url, headers=headers).content
            with open(filepath, 'wb') as f:
                f.write(img_data)
            print(f"✅ 已下载: {filepath}")
            downloaded += 1
        except Exception as e:
            print(f"❌ 下载失败 ({img_url}): {e}")

    print(f"\n🎉 共成功下载 {downloaded} 张图片到 '{save_dir}'")


if __name__ == "__main__":
    # 示例用法
    webpage_url = input("请输入要抓取图片的网页 URL: ").strip()
    output_dir = input("请输入图片保存的本地目录（例如：./images）: ").strip() or "./images"

    if not webpage_url.startswith(('http://', 'https://')):
        print("❌ URL 必须以 http:// 或 https:// 开头")
    else:
        download_images_from_url(webpage_url, output_dir)