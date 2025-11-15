#!/usr/bin/env python3
"""
IG OSINT TOOL — Updated
Features:
 - Optional login (use your IG credentials to access private accounts you can access)
 - Public profile info (safe only)
 - Post listing (date/time/caption/url)
 - Approx account age (earliest post) & last activity (latest post)
 - Save/export profile+post summary to CSV
 - Follower snapshot: store last known follower count and compare to show change
 - Download posts to a folder (uses Instaloader.download_post)
Notes:
 - This tool DOES NOT and CANNOT fetch phone numbers/emails/private data Instagram doesn't provide.
 - If you login, you are responsible for your credentials. Instaloader stores session files in the working dir.
"""

import os
import sys
import csv
import json
import getpass
from datetime import datetime
import instaloader
from instaloader import Instaloader

# ---------- Configuration ----------
DATA_DIR = os.path.expanduser("~/.ig_osint")
SNAPSHOT_FILE = os.path.join(DATA_DIR, "followers_snapshot.json")
os.makedirs(DATA_DIR, exist_ok=True)

# ---------- Utilities ----------
def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def banner():
    clear_screen()
    print("""
\033[32m██\033[0m╗ \033[32m██████\033[0m╗      \033[32m██████\033[0m╗ \033[32m███████\033[0m╗\033[32m██\033[0m╗\033[32m███\033[0m╗   \033[32m██\033[0m╗\033[32m████████\033[0m╗
\033[32m██\033[0m║\033[32m██\033[0m╔════╝     \033[32m██\033[0m╔═══\033[32m██\033[0m╗\033[32m██\033[0m╔════╝\033[32m██\033[0m║\033[32m████\033[0m╗  \033[32m██\033[0m║╚══\033[32m██\033[0m╔══╝
\033[32m██\033[0m║\033[32m██\033[0m║  \033[32m███\033[0m╗    \033[32m██\033[0m║   \033[32m██\033[0m║\033[32m███████\033[0m╗\033[32m██\033[0m║\033[32m██\033[0m╔\033[32m██\033[0m╗ \033[32m██\033[0m║   \033[32m██\033[0m║
\033[32m██\033[0m║\033[32m██\033[0m║   \033[32m██\033[0m║    \033[32m██\033[0m║   \033[32m██\033[0m║╚════\033[32m██\033[0m║\033[32m██\033[0m║\033[32m██\033[0m║╚\033[32m██\033[0m╗\033[32m██\033[0m║   \033[32m██\033[0m║
\033[32m██\033[0m║╚\033[32m██████\033[0m╔╝    ╚\033[32m██████\033[0m╔╝\033[32m███████\033[0m║\033[32m██\033[0m║\033[32m██\033[0m║ ╚\033[32m████\033[0m║   \033[32m██\033[0m║
\033[0m╚═╝ ╚═════╝      ╚═════╝ ╚══════╝╚═╝╚═╝  ╚═══╝   ╚═╝\033[0m\033[41mV3\033[0m
\033[41mCoded By Achik | Updated for you\033[0m

""")

# ---------- Instaloader Instance ----------
def make_loader(with_login=False, username=None, password=None):
    L = instaloader.Instaloader(dirname_pattern="downloads/{target}", download_pictures=False,
                                download_videos=False, download_video_thumbnails=False,
                                save_metadata=False, compress_json=False)
    # Session file will be saved to current directory by default.
    if with_login and username and password:
        try:
            L.login(username, password)
        except Exception as e:
            print("Login failed:", e)
            return None
    return L

# ---------- Profile / Posts Logic ----------
def fetch_profile(L, target_username):
    try:
        profile = instaloader.Profile.from_username(L.context, target_username)
        return profile
    except instaloader.exceptions.ProfileNotExistsException:
        print("Profile does not exist.")
        return None
    except Exception as e:
        print("Error fetching profile:", e)
        return None

def profile_information(L, username):
    profile = fetch_profile(L, username)
    if not profile:
        return

    # Safe prints only (no private fields accessed)
    print("\n\033[33mProfile Informations...\033[0m\n")
    print("\033[32mUsername\033[0m :", profile.username)
    print("\033[32mPhone Number\033[0m : Not Accessible (Instagram Private Data)")
    print("\033[32mID\033[0m :", profile.userid)
    print("\033[32mFull Name\033[0m :", profile.full_name or "N/A")
    print("\033[32mBiography\033[0m :", profile.biography or "N/A")
    print("\033[32mBusiness Category Name\033[0m :", profile.business_category_name or "N/A")
    print("\033[32mExternal URL\033[0m :", profile.external_url or "N/A")
    print("\033[32mFollowed By Viewer\033[0m :", profile.followed_by_viewer)
    print("\033[32mFollowees\033[0m :", profile.followees)
    print("\033[32mFollowers\033[0m :", profile.followers)
    print("\033[32mIs Private\033[0m :", profile.is_private)
    print("\033[32mIs Verified\033[0m :", profile.is_verified)
    print("\033[32mMedia Count\033[0m :", profile.mediacount)
    print("\033[32mProfile Picture URL\033[0m :", profile.profile_pic_url or "N/A")

    # OSINT approximations from posts (public only)
    try:
        posts = list(profile.get_posts())
        if posts:
            first_post = posts[-1]  # get_posts yields newest->oldest
            last_post = posts[0]
            first_date = first_post.date
            last_date = last_post.date
            print("\n\033[35mPublic activity summary (derived from posts):\033[0m")
            print(" - Total posts fetched:", len(posts))
            print(" - First (oldest) public post:", first_date.strftime("%Y-%m-%d %H:%M:%S"))
            print(" - Most recent public post:", last_date.strftime("%Y-%m-%d %H:%M:%S"))
            # Approx account age
            approx_years = (datetime.now() - first_date).days // 365
            print(f" - Approx account age (based on earliest public post): ~{approx_years} years")
        else:
            print("\nNo public posts available to derive activity.")
    except Exception as e:
        print("Could not analyze posts:", e)

def fetch_post_info(L, username, max_posts=50):
    print("\n\033[33mPost Informations...\033[0m\n")
    profile = fetch_profile(L, username)
    if not profile:
        return []

    try:
        posts_gen = profile.get_posts()
        post_info = []
        for i, post in enumerate(posts_gen, start=1):
            if i > max_posts:
                break
            caption = post.caption or "No caption provided"
            post_date = post.date.strftime("%Y-%m-%d")
            post_time = post.date.strftime("%I:%M %p")
            post_info.append({
                "index": i,
                "date": post_date,
                "time": post_time,
                "caption": caption,
                "url": post.url
            })
        return post_info
    except Exception as e:
        print("Error fetching posts:", e)
        return []

def print_post_info(post_info):
    if not post_info:
        print("No post info available.")
        return
    for p in post_info:
        print(f"\033[41mPOST {p['index']}\033[0m")
        print(f"Posted Date: {p['date']}")
        print(f"Posted Time: {p['time']}")
        print(f"Caption: {p['caption']}")
        print(f"Post URL: \033[32m{p['url']}\033[0m")
        print("-" * 50)

# ---------- Downloading ----------
def download_posts(L, username, download_path="IG_OSINT"):
    print("\n\033[33mDownloading posts...\033[0m\n")
    profile = fetch_profile(L, username)
    if not profile:
        return
    target = download_path
    os.makedirs(target, exist_ok=True)
    count = 0
    for i, post in enumerate(profile.get_posts(), start=1):
        try:
            L.download_post(post, target=target)
            count += 1
            print(f"POST {i} downloaded.")
        except Exception as e:
            print(f"Failed to download post {i}: {e}")
    print(f"Downloaded {count} posts to {os.path.abspath(target)}")

# ---------- CSV Export ----------
def export_to_csv(profile, post_info, csv_path):
    try:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["profile_username", "userid", "full_name", "followers", "followees", "is_private", "is_verified"])
            writer.writerow([profile.username, profile.userid, profile.full_name, profile.followers, profile.followees, profile.is_private, profile.is_verified])
            writer.writerow([])
            writer.writerow(["post_index", "date", "time", "caption", "url"])
            for p in post_info:
                writer.writerow([p["index"], p["date"], p["time"], p["caption"], p["url"]])
        print("Exported data to:", csv_path)
    except Exception as e:
        print("CSV export failed:", e)

# ---------- Follower snapshot ----------
def load_snapshots():
    try:
        if os.path.exists(SNAPSHOT_FILE):
            with open(SNAPSHOT_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except:
        pass
    return {}

def save_snapshot(username, followers):
    data = load_snapshots()
    data[username] = {"followers": followers, "timestamp": datetime.now().isoformat()}
    with open(SNAPSHOT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print("Snapshot saved.")

def compare_snapshot(username, current_followers):
    data = load_snapshots()
    if username in data:
        prev = data[username]["followers"]
        diff = current_followers - prev
        print(f"Previous snapshot: {prev} followers (taken {data[username]['timestamp']})")
        print(f"Now: {current_followers} followers -> Change: {diff:+d}")
    else:
        print("No previous snapshot for this user. Use 'Save follower snapshot' to store current value.")

# ---------- Menu ----------
def options_menu(L, username):
    while True:
        print("\n\033[1;34mOptions:\033[0m")
        print("\033[1;33m[1]\033[0m \033[1;32mProfile Information\033[0m")
        print("\033[1;33m[2]\033[0m \033[1;32mPost Information (list)\033[0m")
        print("\033[1;33m[3]\033[0m \033[1;32mDownload all posts\033[0m")
        print("\033[1;33m[4]\033[0m \033[1;32mExport profile+posts to CSV\033[0m")
        print("\033[1;33m[5]\033[0m \033[1;32mSave follower snapshot\033[0m")
        print("\033[1;33m[6]\033[0m \033[1;32mCompare with last follower snapshot\033[0m")
        print("\033[1;33m[7]\033[0m \033[1;32mChange Username\033[0m")
        print("\033[1;33m[8]\033[0m \033[1;32mGet Help (open site)\033[0m")
        print("\033[1;33m[9]\033[0m \033[1;32mExit\033[0m")

        choice = input("\nEnter your choice: ").strip()
        if choice == "1":
            banner()
            profile_information(L, username)
        elif choice == "2":
            banner()
            posts = fetch_post_info(L, username, max_posts=200)
            print_post_info(posts)
        elif choice == "3":
            banner()
            path = input("Download folder name (default IG_OSINT): ").strip() or "IG_OSINT"
            download_posts(L, username, download_path=path)
        elif choice == "4":
            banner()
            profile = fetch_profile(L, username)
            if not profile:
                continue
            posts = fetch_post_info(L, username, max_posts=500)
            csv_path = input("CSV path (default profile_posts.csv): ").strip() or "profile_posts.csv"
            export_to_csv(profile, posts, csv_path)
        elif choice == "5":
            profile = fetch_profile(L, username)
            if not profile:
                continue
            save_snapshot(username, profile.followers)
        elif choice == "6":
            profile = fetch_profile(L, username)
            if not profile:
                continue
            compare_snapshot(username, profile.followers)
        elif choice == "7":
            username = input("Enter new Instagram username: ").strip()
            print("Username changed.")
        elif choice == "8":
            try:
                os.system("termux-open-url https://termuxcommands.com")
            except:
                print("Open this URL in your browser: https://termuxcommands.com")
        elif choice == "9":
            print("Exiting...")
            sys.exit(0)
        else:
            print("Invalid choice. Try again.")

def main():
    banner()
    print("Login to Instagram? (needed to access private accounts you have access to).")
    do_login = input("Login now? [y/N]: ").strip().lower() == "y"
    L = None
    if do_login:
        login_user = input("IG username: ").strip()
        login_pass = getpass.getpass("IG password (input hidden): ")
        L = make_loader(with_login=True, username=login_user, password=login_pass)
        if L is None:
            print("Proceeding without login (public-only).")
            L = make_loader(with_login=False)
    else:
        L = make_loader(with_login=False)

    username = input("\nEnter Instagram username to investigate: ").strip()
    options_menu(L, username)

if __name__ == "__main__":
    main()