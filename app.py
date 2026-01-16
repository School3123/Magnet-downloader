import streamlit as st
import libtorrent as lt
import time
import os
import shutil

# ダウンロード保存先ディレクトリ
DOWNLOAD_DIR = "downloads"

# ディレクトリが存在しない場合は作成
if not os.path.exists(DOWNLOAD_DIR):
    os.makedirs(DOWNLOAD_DIR)

st.set_page_config(page_title="Magnet Downloader", layout="wide")

st.title("🧲 Python Magnet Downloader UI")

# --- サイドバー: 設定と説明 ---
st.sidebar.header("About")
st.sidebar.info("GitHub Codespacesで動作するダウンローダーです。")
st.sidebar.warning("⚠️ 法的に問題のないファイルのダウンロードにのみ使用してください。")

# --- メインエリア: Magnet Input ---
st.header("1. Magnet Link Input")
magnet_link = st.text_input("Paste Magnet Link here:", placeholder="magnet:?xt=urn:btih:...")

# --- 機能: Magnet to CMD ---
if magnet_link:
    st.subheader("🛠 Magnet to CMD Generator")
    st.markdown("コマンドラインツール(aria2cなど)で使用する場合のコマンド:")
    
    cmd_option = st.selectbox("Tool Type", ["aria2c", "transmission-cli", "wget (wrapper)"])
    
    if cmd_option == "aria2c":
        cmd_str = f'aria2c "{magnet_link}"'
    elif cmd_option == "transmission-cli":
        cmd_str = f'transmission-cli "{magnet_link}" -w {DOWNLOAD_DIR}'
    else:
        cmd_str = f'echo "{magnet_link}"' # Placeholder
        
    st.code(cmd_str, language="bash")

# --- 機能: ダウンロード実行 ---
st.header("2. Download Processor")

if st.button("Start Download to Server"):
    if not magnet_link.startswith("magnet:?"):
        st.error("有効なMagnetリンクではありません。")
    else:
        status_text = st.empty()
        progress_bar = st.progress(0)
        
        # Libtorrent セッション開始
        ses = lt.session()
        ses.listen_on(6881, 6891)
        
        params = {
            'save_path': DOWNLOAD_DIR,
            'storage_mode': lt.storage_mode_t(2),
        }
        
        handle = lt.add_magnet_uri(ses, magnet_link, params)
        ses.start_dht()

        st.info("メタデータを取得中... (これには数分かかる場合があります)")
        
        # メタデータの取得待ち
        while not handle.has_metadata():
            time.sleep(1)
        
        st.success(f"メタデータ取得完了: {handle.name()}")
        
        # ダウンロードループ
        while handle.status().state != lt.torrent_status.seeding:
            s = handle.status()
            state_str = ['queued', 'checking', 'downloading_metadata', 
                         'downloading', 'finished', 'seeding', 'allocating']
            
            progress = s.progress * 100
            progress_bar.progress(int(progress))
            
            status_text.text(
                f'Status: {state_str[s.state]} '
                f'| Progress: {progress:.2f}% '
                f'| Peers: {s.num_peers} '
                f'| Speed: {s.download_rate / 1000:.1f} kB/s'
            )
            
            if s.state == lt.torrent_status.seeding or progress >= 100:
                break
                
            time.sleep(1)
            
        st.success("ダウンロード完了！下のファイルマネージャーを確認してください。")

# --- 機能: Saved File Download UI ---
st.header("3. File Manager (Saved Files)")
st.markdown("Codespaces(サーバー)に保存されたファイルをローカルPCにダウンロードします。")

# ファイルリストの更新ボタン
if st.button("Refresh File List"):
    st.rerun()

files = []
for root, dirs, filenames in os.walk(DOWNLOAD_DIR):
    for filename in filenames:
        filepath = os.path.join(root, filename)
        # ファイルサイズ計算
        size_bytes = os.path.getsize(filepath)
        size_mb = size_bytes / (1024 * 1024)
        files.append({"path": filepath, "name": filename, "size": size_mb})

if not files:
    st.write("保存されたファイルはありません。")
else:
    for f in files:
        col1, col2, col3 = st.columns([3, 1, 1])
        with col1:
            st.write(f"📄 **{f['name']}**")
        with col2:
            st.write(f"{f['size']:.2f} MB")
        with col3:
            # Streamlitのダウンロードボタン機能
            with open(f['path'], "rb") as file:
                btn = st.download_button(
                    label="Download",
                    data=file,
                    file_name=f['name'],
                    mime="application/octet-stream"
                )

st.markdown("---")
st.caption("Powered by Streamlit & Libtorrent")
