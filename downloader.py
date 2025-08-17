import io
import os
import streamlit as st
from pytube import YouTube

st.set_page_config(page_title="Simple YouTube Downloader", page_icon="🎥", layout="centered")
st.title("🎥 Simple YouTube Downloader")

st.write("URL daalo, type select karo, **Download** dabao — aur neeche se file download kar lo.")

url = st.text_input("YouTube URL")

download_type = st.radio(
    "Download type",
    ["Video (MP4)", "Audio only (M4A/WebM)"],
    horizontal=True
)

placeholder = st.empty()
downloaded_bytes = None
download_name = None

def on_progress(stream, chunk, bytes_remaining):
    total = stream.filesize
    done = total - bytes_remaining
    pct = int(done / total * 100)
    placeholder.progress(min(pct, 100))

if st.button("Download"):
    if not url.strip():
        st.error("URL daalo.")
    else:
        try:
            yt = YouTube(url, on_progress_callback=on_progress)
            st.info(f"Title: **{yt.title}**")

            if download_type.startswith("Video"):
                # progressive MP4 (video+audio)
                stream = (
                    yt.streams.filter(progressive=True, file_extension="mp4")
                    .order_by("resolution")
                    .desc()
                    .first()
                )
                if stream is None:
                    st.warning("Progressive MP4 stream nahi mili. 720p/360p try hoti hai usually.")
                    stream = yt.streams.get_highest_resolution()
                st.write(f"Selected: {stream.resolution} • {round(stream.filesize/1_048_576, 2)} MB")
            else:
                # audio-only (usually m4a/webm)
                stream = yt.streams.filter(only_audio=True).order_by("abr").desc().first()
                abr = getattr(stream, "abr", "audio")
                st.write(f"Selected: {abr} • {round(stream.filesize/1_048_576, 2)} MB")

            # download to memory buffer
            buffer = io.BytesIO()
            # pytube requires file path; we’ll download to a temp file then read
            tmp_dir = "tmp_dl"
            os.makedirs(tmp_dir, exist_ok=True)
            temp_path = stream.download(output_path=tmp_dir, filename="temp_file")
            with open(temp_path, "rb") as f:
                buffer.write(f.read())
            os.remove(temp_path)
            buffer.seek(0)

            # decide filename
            safe_title = "".join(c if c.isalnum() or c in " _-." else "_" for c in yt.title).strip() or "video"
            if download_type.startswith("Video"):
                download_name = f"{safe_title}.mp4"
            else:
                # true MP3 conversion ke liye ffmpeg chahiye hota — yahan direct audio container hi dein
                ext = stream.subtype or "m4a"
                download_name = f"{safe_title}.{ext}"

            downloaded_bytes = buffer.getvalue()
            st.success("Ho gaya! Neeche se download kar lo ✅")

            st.download_button(
                label=f"⬇️ Download {download_name}",
                data=downloaded_bytes,
                file_name=download_name,
                mime="application/octet-stream"
            )
        except Exception as e:
            st.error(f"Download fail ho gaya: {e}")
        finally:
            placeholder.empty()

st.caption(
    "Note: MP3 conversion ke liye ffmpeg chahiye hota hai. "
    "Yeh app simple video (MP4) aur audio (M4A/WebM) deta hai."
)

