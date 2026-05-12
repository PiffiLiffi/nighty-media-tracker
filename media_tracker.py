# media_tracker.py - Nighty Discord Selfbot Plugin
# Tracks and saves images, videos, and embeds from a specific user with GUI viewer

import discord
from discord.ext import commands
import os
import asyncio
import tkinter as tk
from tkinter import ttk, messagebox
import threading
from datetime import datetime
import requests
from PIL import Image, ImageTk
import io

# Configuration
TARGET_USER_ID = 123456789012345678  # ← CHANGE THIS to the user's Discord ID
SAVE_FOLDER = "saved_media"
os.makedirs(SAVE_FOLDER, exist_ok=True)

class MediaTracker(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.saved_files = []
        self.gui_running = False
        self.root = None

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.id != TARGET_USER_ID:
            return

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        saved_any = False

        # Handle attachments (images, videos, files)
        for attachment in message.attachments:
            try:
                ext = attachment.filename.split(".")[-1].lower()
                filename = f"{timestamp}_{attachment.filename}"
                filepath = os.path.join(SAVE_FOLDER, filename)
                
                await attachment.save(filepath)
                self.saved_files.append({
                    "type": "attachment",
                    "filename": filename,
                    "url": attachment.url,
                    "path": filepath,
                    "time": timestamp,
                    "message_url": message.jump_url
                })
                saved_any = True
                print(f"[MediaTracker] Saved attachment: {filename}")
            except Exception as e:
                print(f"[MediaTracker] Error saving attachment: {e}")

        # Handle embeds (images, videos, thumbnails, etc.)
        for embed in message.embeds:
            try:
                if embed.image and embed.image.url:
                    self._save_embed_media(embed.image.url, "image", timestamp)
                    saved_any = True
                if embed.video and embed.video.url:
                    self._save_embed_media(embed.video.url, "video", timestamp)
                    saved_any = True
                if embed.thumbnail and embed.thumbnail.url:
                    self._save_embed_media(embed.thumbnail.url, "thumbnail", timestamp)
            except Exception as e:
                print(f"[MediaTracker] Error processing embed: {e}")

        if saved_any:
            self.refresh_gui()

    def _save_embed_media(self, url, media_type, timestamp):
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                ext = url.split(".")[-1].split("?")[0].lower() or "mp4" if media_type == "video" else "png"
                filename = f"{timestamp}_embed_{media_type}.{ext}"
                filepath = os.path.join(SAVE_FOLDER, filename)
                
                with open(filepath, "wb") as f:
                    f.write(response.content)
                
                self.saved_files.append({
                    "type": "embed",
                    "filename": filename,
                    "url": url,
                    "path": filepath,
                    "time": timestamp
                })
                print(f"[MediaTracker] Saved embed {media_type}: {filename}")
        except Exception as e:
            print(f"[MediaTracker] Error saving embed media: {e}")

    def launch_gui(self):
        if self.gui_running:
            return
        self.gui_running = True
        threading.Thread(target=self._run_gui, daemon=True).start()

    def _run_gui(self):
        self.root = tk.Tk()
        self.root.title("Nighty Media Tracker")
        self.root.geometry("1000x700")
        self.root.configure(bg="#2f3136")

        tk.Label(self.root, text=f"Media Tracker - Monitoring User ID: {TARGET_USER_ID}", 
                 font=("Arial", 14, "bold"), bg="#2f3136", fg="#ffffff").pack(pady=10)

        # Treeview
        columns = ("Time", "Type", "Filename", "View")
        tree = ttk.Treeview(self.root, columns=columns, show="headings")
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=200 if col != "Filename" else 400)
        tree.pack(fill="both", expand=True, padx=10, pady=10)

        def refresh_tree():
            for item in tree.get_children():
                tree.delete(item)
            for item in reversed(self.saved_files[-100:]):  # Show latest 100
                tree.insert("", "end", values=(
                    item["time"], 
                    item["type"], 
                    item["filename"],
                    "Open"
                ))

        refresh_tree()

        def on_double_click(event):
            selection = tree.selection()
            if not selection:
                return
            index = tree.index(selection[0])
            file_data = self.saved_files[-100:][::-1][index]  # rough mapping
            try:
                os.startfile(file_data["path"])  # Opens with default app
            except Exception as e:
                messagebox.showerror("Error", str(e))

        tree.bind("<Double-1>", on_double_click)

        tk.Button(self.root, text="Refresh List", command=refresh_tree, bg="#7289da", fg="white").pack(pady=5)
        tk.Button(self.root, text="Open Save Folder", command=lambda: os.startfile(SAVE_FOLDER)).pack(pady=5)

        self.root.protocol("WM_DELETE_WINDOW", lambda: setattr(self, 'gui_running', False) or self.root.destroy())
        self.root.mainloop()

    @commands.command()
    async def mediatracker(self, ctx):
        """Launch the Media Tracker GUI"""
        await ctx.send("🚀 Launching Media Tracker GUI...")
        self.launch_gui()

# Setup for Nighty
def setup(bot):
    bot.add_cog(MediaTracker(bot))
    print("[MediaTracker] Plugin loaded successfully! Use !mediatracker to open GUI.")
