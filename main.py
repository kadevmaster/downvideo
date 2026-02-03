import yt_dlp
import sys
import os
import argparse
import re
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import requests
import csv
try:
    import openpyxl
    HAS_OPENPYXL = True
except Exception:
    HAS_OPENPYXL = False

# Ensure console uses UTF-8 so printing Vietnamese characters won't fail in Windows console
try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass

def get_taivideo_data(url):
    headers = {
        'accept': '*/*',
        'accept-language': 'en-US,en;q=0.9,vi-VN;q=0.8,vi;q=0.7',
        'content-type': 'application/json',
        'cookie': '_ga=GA1.1.166981610.1767743067; _ga_G7Z56FWRCF=GS2.1.s1767746172$o2$g0$t1767746172$j60$l0$h0; _lscache_vary=7389ff7c34ffdb42c00e723529813552; Z_Hovering_Pu_hour_1={"count":0}; _ga_2KDRLN4TTQ=GS2.1.s1769912733$o2$g1$t1769913824$j22$l0$h0; cf_clearance=K7ED6GTSEQEByJTHYnTvzPEQQjVXdU8vKHnwB9MxAY8-1769913824-1.2.1.1-KyTuVF6YFk6zGjP0dUccGzT3VVUyVU0nQ3Y3B15E__kfgmHsMyhlA9qxgFG5ai12xHjH4phagKSMjLFgJMYZqpbzpwsRRT0aoMwablt9RbezAomlu9BDCaONCB2pZNqLebQA9GOepVskcOpPp4x8WK6KAzzPaRpUrDXmoW9npgSqqht1C2itlEGjOTT83KYU8iR9m8yM1_9urqP1iu5pDDhPeF0oQ5sb_wLoAUekvxI',
        'origin': 'https://taivideo.vn',
        'priority': 'u=1, i',
        'referer': 'https://taivideo.vn/',
        'sec-ch-ua': '"Not(A:Brand";v="8", "Chromium";v="144", "Google Chrome";v="144"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36'
    }
    data = {'url': url}
    try:
        response = requests.post('https://taivideo.vn/tiktok.php', headers=headers, json=data, timeout=10)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return None

def unique_path(path):
    """Return a non-existing path by appending _1, _2, ... before the extension if needed."""
    base, ext = os.path.splitext(path)
    i = 1
    new_path = path
    while os.path.exists(new_path):
        new_path = f"{base}_{i}{ext}"
        i += 1
    return new_path

def fetch_tiktok_user_videos(user_url, sort_by='likes', top_n=None, fast_fetch=False):
    """
    Lấy danh sách video từ trang người dùng TikTok (ví dụ: https://www.tiktok.com/@username)
    Trả về danh sách URL video, sắp xếp theo sort_by ('likes','views','comments','date') và giới hạn top_n nếu có.

    Cải tiến:
    - Chỉ chọn URL chứa '/video/'
    - Loại trùng lặp URL
    - Nếu có thể, chỉ lấy video thuộc username trong user_url
    - Sắp xếp và sau đó lấy Top N
    """
    try:
        # Try to extract username from user_url
        username = None
        m = re.search(r'@([^/?#]+)', user_url)
        if m:
            username = m.group(1).lower()

        # Build yt-dlp options. If sorting by date and top_n is set, limit playlist extraction to top_n entries.
        # If fast_fetch is True, also limit playlist extraction to top_n regardless of sort (fast mode, may reduce accuracy).
        ydl_opts = {'ignoreerrors': True}
        if top_n and (sort_by == 'date' or fast_fetch):
            try:
                ydl_opts['playlistend'] = int(top_n)
                mode = 'date' if sort_by == 'date' else 'fast'
                print(f"Limiting playlist extraction to first {int(top_n)} items (mode={mode})")
            except Exception:
                pass

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(user_url, download=False)
            entries = info.get('entries') or []
            videos = []
            seen = set()
            for e in entries:
                if not e:
                    continue
                url = e.get('webpage_url') or e.get('url')
                if url and not url.startswith('http'):
                    url = f"https://www.tiktok.com{url}"
                if not url:
                    continue
                # Only keep video URLs
                if '/video/' not in url:
                    continue
                # If username available, ensure the URL belongs to that user
                if username and f"/@{username}/" not in url.lower():
                    continue
                # Deduplicate
                if url in seen:
                    continue
                seen.add(url)

                like = e.get('like_count') or e.get('likes') or e.get('likeCount') or 0
                view = e.get('view_count') or e.get('play_count') or e.get('playCount') or 0
                comment = e.get('comment_count') or e.get('comments') or 0

                # Normalize date: try upload_date (YYYYMMDD) or timestamp
                date_value = 0
                ud = e.get('upload_date') or e.get('timestamp') or e.get('release_timestamp')
                if ud:
                    try:
                        if isinstance(ud, str) and len(ud) == 8 and ud.isdigit():
                            date_value = int(ud)
                        else:
                            date_value = int(ud)
                    except Exception:
                        date_value = 0

                videos.append({'url': url, 'likes': int(like or 0), 'views': int(view or 0), 'comments': int(comment or 0), 'date': date_value})

            key = sort_by if sort_by in ('likes','views','comments','date') else 'likes'
            videos.sort(key=lambda x: x.get(key, 0), reverse=True)
            if top_n:
                videos = videos[:int(top_n)]
            return [v['url'] for v in videos]
    except Exception:
        return []

def download_video(url, output_path='.'):
    """
    Tải video từ URL (YouTube, TikTok, v.v.) sử dụng yt-dlp
    """
    ydl_opts = {
        'outtmpl': os.path.join(output_path, '%(title)s_%(id)s.%(ext)s'),
        'format': 'best[ext=mp4]',
        'extractor_args': {'tiktok': {'webpage_download': ['playwright:chromium']}},
        'restrictfilenames': True,
    }

    try:
        # Check formats first
        with yt_dlp.YoutubeDL({'listformats': True, 'quiet': True}) as ydl_check:
            info = ydl_check.extract_info(url, download=False)
            formats = info.get('formats', [])
            video_formats = [f for f in formats if f.get('vcodec') != 'none']
            if not video_formats:
                # Try taivideo.vn
                taivideo_data = get_taivideo_data(url)
                if taivideo_data and taivideo_data.get('ok') and taivideo_data['data'].get('videos'):
                    video_info = taivideo_data['data']['videos'][0]
                    video_url = video_info['url']
                    filename = taivideo_data['data']['filename'].replace('taivideo.vn - ', '')
                    filename = os.path.basename(filename)
                    if not os.path.splitext(filename)[1]:
                        filename += '.mp4'

                    # Download video
                    video_response = requests.get(video_url, stream=True, timeout=30)
                    video_path = os.path.join(output_path, filename)
                    video_path = unique_path(video_path)
                    with open(video_path, 'wb') as f:
                        for chunk in video_response.iter_content(chunk_size=8192):
                            f.write(chunk)

                    # Silent taivideo download (no notification)
                    return True
                else:
                    # Fallback: try taivideo.vn automatically (no manual confirm)
                    taivideo_url = f"https://taivideo.vn/?url={url}"
                    # Try to get taivideo data either from original URL or taivideo query URL
                    taivideo_data = get_taivideo_data(url) or get_taivideo_data(taivideo_url)
                    if taivideo_data and taivideo_data.get('ok') and taivideo_data['data'].get('videos'):
                        video_info = taivideo_data['data']['videos'][0]
                        video_url = video_info['url']
                        filename = taivideo_data['data']['filename'].replace('taivideo.vn - ', '')
                        filename = os.path.basename(filename)
                        if not os.path.splitext(filename)[1]:
                            filename += '.mp4'

                        # Download video
                        video_response = requests.get(video_url, stream=True, timeout=30)
                        video_path = os.path.join(output_path, filename)
                        video_path = unique_path(video_path)
                        with open(video_path, 'wb') as f:
                            for chunk in video_response.iter_content(chunk_size=8192):
                                f.write(chunk)

                        # Silent taivideo download (no notification)
                        return True
                    else:
                        # Fallback to audio using yt-dlp
                        ydl_opts['format'] = 'bestaudio/best'
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            print(f"Đang tải video từ: {url}")
            ydl.download([url])
        print("Tải thành công!")
        return True
        return True
    except Exception as e:
        print(f"Lỗi khi tải video: {e}")
        return False

def download_videos(urls, output_path, expand_profile=False, sort_by='likes', top_n=None, fast_fetch=False):
    output_path = os.path.abspath(output_path)
    if not os.path.exists(output_path):
        os.makedirs(output_path)
    success_count = 0
    for url in urls:
        url = url.strip()
        if expand_profile and 'tiktok.com/@' in url.lower():
            video_urls = fetch_tiktok_user_videos(url, sort_by=sort_by, top_n=top_n, fast_fetch=fast_fetch)
            for vu in video_urls:
                if download_video(vu, output_path):
                    success_count += 1
        else:
            if download_video(url, output_path):
                success_count += 1
    return success_count

def start_download():
    links_text = links_entry.get("1.0", tk.END).strip()
    output_path = path_entry.get()
    if not links_text:
        messagebox.showerror("Lỗi", "Vui lòng nhập danh sách link!")
        return
    if not output_path:
        messagebox.showerror("Lỗi", "Vui lòng chọn thư mục output!")
        return
    # Read options
    expand_profile = False
    sort_by = 'likes'
    top_n = None
    fast_fetch = False
    try:
        expand_profile = expand_var.get()
        sort_by = sort_var.get()
        top_n_text = top_n_entry.get().strip()
        top_n = int(top_n_text) if top_n_text else None
        fast_fetch = fast_var.get()
    except Exception:
        pass
    output_path = os.path.abspath(output_path)
    urls = links_text.split(';')
    success = download_videos(urls, output_path, expand_profile=expand_profile, sort_by=sort_by, top_n=top_n, fast_fetch=fast_fetch)
    messagebox.showinfo("Hoàn thành", f"Tải thành công {success} video(s)!")

def choose_directory():
    dir_path = filedialog.askdirectory()
    if dir_path:
        path_entry.delete(0, tk.END)
        path_entry.insert(0, dir_path)

# GUI preview functionality
def get_video_info(url):
    try:
        with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
            info = ydl.extract_info(url, download=False)
            if not info:
                return None
            title = info.get('title') or info.get('display_id') or ''
            likes = info.get('like_count') or info.get('likes') or info.get('likeCount') or 0
            views = info.get('view_count') or info.get('play_count') or 0
            comments = info.get('comment_count') or info.get('comments') or 0
            upload = info.get('upload_date') or info.get('timestamp') or ''
            return {'url': url, 'title': title, 'likes': int(likes or 0), 'views': int(views or 0), 'comments': int(comments or 0), 'date': str(upload)}
    except Exception:
        return {'url': url, 'title': '', 'likes':0, 'views':0, 'comments':0, 'date':''}

def preview_videos():
    links_text = links_entry.get("1.0", tk.END).strip()
    if not links_text:
        messagebox.showerror("Lỗi", "Vui lòng nhập danh sách link!")
        return
    expand_profile = False
    sort_by = 'likes'
    top_n = None
    fast_fetch_local = False
    try:
        expand_profile = expand_var.get()
        sort_by = sort_var.get()
        top_n_text = top_n_entry.get().strip()
        top_n = int(top_n_text) if top_n_text else None
        fast_fetch_local = fast_var.get()
    except Exception:
        pass

    urls = [u.strip() for u in links_text.split(';') if u.strip()]
    info_list = []
    for u in urls:
        if expand_profile and 'tiktok.com/@' in u.lower():
            found = fetch_tiktok_user_videos(u, sort_by=sort_by, top_n=top_n, fast_fetch=fast_fetch_local)
            for fu in found:
                info = get_video_info(fu)
                if info:
                    info_list.append(info)
        else:
            info = get_video_info(u)
            if info:
                info_list.append(info)

    # Deduplicate while preserving order by URL
    seen = set()
    deduped = []
    for item in info_list:
        v = item.get('url')
        if v and v not in seen:
            seen.add(v)
            deduped.append(item)

    # Create preview window
    win = tk.Toplevel(root)
    win.title("Preview videos")
    win.geometry("900x600")

    tk.Label(win, text=f"Đã tìm thấy {len(deduped)} video (từ {len(urls)} nguồn)").pack(anchor='w', padx=10, pady=5)
    lb_frame = tk.Frame(win)
    lb_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    listbox = tk.Listbox(lb_frame, selectmode=tk.MULTIPLE)
    listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    sb = tk.Scrollbar(lb_frame, orient=tk.VERTICAL, command=listbox.yview)
    sb.pack(side=tk.RIGHT, fill=tk.Y)
    listbox.config(yscrollcommand=sb.set)

    for v in deduped:
        title = v.get('title') or v.get('url')
        listbox.insert(tk.END, f"{title}  [{v.get('views',0)} views | {v.get('likes',0)} likes]")

    def _download_selected_thread(urls_list, out_path):
        success = download_videos(urls_list, out_path, expand_profile=False)
        root.after(0, lambda: messagebox.showinfo("Hoàn thành", f"Tải thành công {success}/{len(urls_list)} video(s)!"))

    def download_selected():
        sel = listbox.curselection()
        if not sel:
            messagebox.showinfo("Thông báo", "Vui lòng chọn ít nhất một video để tải.")
            return
        selected_urls = [deduped[i]['url'] for i in sel]
        out_path = path_entry.get()
        if not out_path:
            messagebox.showerror("Lỗi", "Vui lòng chọn thư mục output trước khi tải.")
            return
        win.destroy()
        t = threading.Thread(target=_download_selected_thread, args=(selected_urls, out_path), daemon=True)
        t.start()

    def export_to_excel():
        if not deduped:
            messagebox.showinfo("Thông báo", "Không có dữ liệu để xuất.")
            return
        default_ext = ".xlsx" if HAS_OPENPYXL else ".csv"
        file_path = filedialog.asksaveasfilename(defaultextension=default_ext, filetypes=[("Excel files","*.xlsx"),("CSV files","*.csv")])
        if not file_path:
            return
        try:
            if HAS_OPENPYXL and file_path.lower().endswith('.xlsx'):
                wb = openpyxl.Workbook()
                ws = wb.active
                ws.append(['URL','Title','Views','Likes','Comments','Date'])
                for item in deduped:
                    ws.append([item.get('url'), item.get('title'), item.get('views'), item.get('likes'), item.get('comments'), item.get('date')])
                wb.save(file_path)
                messagebox.showinfo("Hoàn thành", f"Đã xuất file Excel: {file_path}")
            else:
                with open(file_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['URL','Title','Views','Likes','Comments','Date'])
                    for item in deduped:
                        writer.writerow([item.get('url'), item.get('title'), item.get('views'), item.get('likes'), item.get('comments'), item.get('date')])
                messagebox.showinfo("Hoàn thành", f"Đã xuất file CSV: {file_path}")
        except Exception as ex:
            messagebox.showerror("Lỗi", f"Không thể xuất file: {ex}")

    btn_frame = tk.Frame(win)
    btn_frame.pack(fill=tk.X, pady=5)
    tk.Button(btn_frame, text="Tải các mục đã chọn", command=download_selected).pack(side=tk.LEFT, padx=5)
    tk.Button(btn_frame, text="Tải tất cả", command=lambda: [win.destroy(), threading.Thread(target=_download_selected_thread, args=([d['url'] for d in deduped], path_entry.get()), daemon=True).start()]).pack(side=tk.LEFT, padx=5)
    tk.Button(btn_frame, text="Xuất Excel", command=export_to_excel).pack(side=tk.LEFT, padx=5)
    tk.Button(btn_frame, text="Đóng", command=win.destroy).pack(side=tk.RIGHT, padx=5)

def main():
    if len(sys.argv) > 1:
        parser = argparse.ArgumentParser(description="Video Downloader")
        parser.add_argument('urls', help='Danh sách URL cách nhau bằng ;')
        parser.add_argument('output', help='Thư mục output')
        parser.add_argument('--expand-profile', action='store_true', help='Nếu URL là trang TikTok người dùng, lấy Top N video')
        parser.add_argument('--top', type=int, default=None, help='Giới hạn số video (Top N)')
        parser.add_argument('--sort', choices=['likes','views','comments','date'], default='likes', help='Sắp xếp video khi mở trang người dùng TikTok')
        parser.add_argument('--fast', action='store_true', help='Giới hạn fetch chỉ lấy Top N mục để tăng tốc (có thể giảm độ chính xác khi sắp xếp theo likes/views/comments)')
        parser.add_argument('--list-videos', action='store_true', help='Chỉ liệt kê video từ profile (không tải) — dùng cho kiểm thử')
        args = parser.parse_args()
        urls = args.urls.split(';')
        output_path = args.output
        if args.list_videos:
            # Print found video URLs for each provided URL/profile and exit
            for u in urls:
                u = u.strip()
                if args.expand_profile and 'tiktok.com/@' in u.lower():
                    found = fetch_tiktok_user_videos(u, sort_by=args.sort, top_n=args.top, fast_fetch=args.fast)
                    note = ''
                    if args.fast and args.sort != 'date':
                        note = ' (fast mode: limited fetch, may not be exact top N for this sort)'
                    print(f"Profile: {u} -> found {len(found)} videos (showing up to {args.top or 'all'}){note}:")
                    for i,vu in enumerate(found, start=1):
                        print(f" {i}. {vu}")
                else:
                    print(f"URL: {u}")
            return

        download_videos(urls, output_path, expand_profile=args.expand_profile, sort_by=args.sort, top_n=args.top)
        return
    else:
        # GUI mode
        global root, links_entry, path_entry, expand_var, top_n_entry, sort_var
        root = tk.Tk()
        root.title("Video Downloader")
        # Larger default window and make it resizable/maximized for more space
        root.geometry("900x700")
        root.minsize(700, 500)
        try:
            root.state('zoomed')  # maximize window on Windows
        except Exception:
            pass

        # Top area with expandable text box
        top_frame = tk.Frame(root)
        top_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        tk.Label(top_frame, text="Danh sách link (cách nhau bằng ;):").pack(anchor='w')
        links_frame = tk.Frame(top_frame)
        links_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        links_entry = tk.Text(links_frame, height=15, width=100, wrap='none')
        links_entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y = tk.Scrollbar(links_frame, orient=tk.VERTICAL, command=links_entry.yview)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        links_entry.configure(yscrollcommand=scroll_y.set)

        # Options for TikTok profile expansion
        opts_frame = tk.Frame(root)
        opts_frame.pack(fill=tk.X, padx=10, pady=5)
        expand_var = tk.BooleanVar()
        tk.Checkbutton(opts_frame, text="Mở trang TikTok (lấy Top N video)", variable=expand_var).pack(side=tk.LEFT, padx=5)
        tk.Label(opts_frame, text="Top N:").pack(side=tk.LEFT)
        top_n_entry = tk.Entry(opts_frame, width=7)
        top_n_entry.pack(side=tk.LEFT, padx=5)
        tk.Label(opts_frame, text="Sắp xếp theo:").pack(side=tk.LEFT, padx=(10,0))
        sort_var = tk.StringVar(value='likes')
        tk.OptionMenu(opts_frame, sort_var, 'likes', 'views', 'comments', 'date').pack(side=tk.LEFT)
        fast_var = tk.BooleanVar()
        tk.Checkbutton(opts_frame, text="Giới hạn fetch (Fast mode)", variable=fast_var).pack(side=tk.LEFT, padx=10)
        tk.Label(opts_frame, text="(Fast: chỉ lấy Top N, nhanh nhưng có thể không chính xác khi sắp xếp không theo date)", fg='gray').pack(side=tk.LEFT, padx=5)
        # Output directory area
        out_frame = tk.Frame(root)
        out_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(out_frame, text="Thư mục output:").pack(anchor='w')
        path_frame = tk.Frame(out_frame)
        path_frame.pack(fill=tk.X, pady=5)
        path_entry = tk.Entry(path_frame)
        path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(path_frame, text="Chọn thư mục", command=choose_directory).pack(side=tk.RIGHT)

        # Action button
        btn_frame = tk.Frame(root)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        tk.Button(btn_frame, text="Bắt đầu tải", command=start_download).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Xem trước", command=preview_videos).pack(side=tk.LEFT, padx=5)

        root.mainloop()

if __name__ == "__main__":
    main()