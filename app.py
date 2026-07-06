import streamlit as st
import mysql.connector
import pandas as pd
from datetime import datetime

# --- Page Configuration ---
st.set_page_config(page_title="EchoStream", layout="wide", initial_sidebar_state="expanded")

# --- Custom CSS ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@600;700;800&family=Inter:wght@400;500;600&display=swap');

header[data-testid="stHeader"] { background-color: transparent !important; }
.stApp { background-color: #121212 !important; color: #FFFFFF !important; }

/* ── Sidebar ── */
[data-testid="stSidebar"] { background-color: #000000 !important; }
[data-testid="stSidebar"] * { color: #FFFFFF !important; }
[data-testid="stSidebar"] [data-testid="stRadio"] label {
    color: #FFFFFF !important;
    font-size: 1rem !important;
    font-weight: 600 !important;
    font-family: 'Montserrat', sans-serif !important;
    padding: 6px 0 !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] input[type="radio"] {
    accent-color: #1DB954 !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-checked="true"],
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    color: #1DB954 !important;
}
[data-testid="stSidebar"] small,
[data-testid="stSidebar"] .st-emotion-cache-nahz7x,
[data-testid="stSidebar"] p { color: #DDDDDD !important; }

/* ── Expanders ── */
[data-testid="stExpander"] > details > summary {
    background-color: #1E1E1E !important;
    border-radius: 6px !important;
}
[data-testid="stExpander"] > details > summary p,
[data-testid="stExpander"] > details > summary span,
[data-testid="stExpander"] > details > summary {
    color: #FFFFFF !important;
    font-weight: 600 !important;
}
[data-testid="stExpander"] > details > summary:hover {
    background-color: #2A2A2A !important;
}
[data-testid="stExpander"] > details {
    background-color: #181818 !important;
    border: 1px solid #333 !important;
    border-radius: 6px !important;
}

/* ── General ── */
h1, h2, h3 { font-family: 'Montserrat', sans-serif !important; color: #FFFFFF !important; }
.stButton > button { background-color: #1DB954 !important; border-radius: 20px !important; color: #000000 !important; font-weight: bold !important; }
.group-box { background-color: #2A2A2A; padding: 20px; border-radius: 8px; border-left: 4px solid #1DB954; }
</style>
""", unsafe_allow_html=True)

# --- 1. Database Connection & Helpers ---
@st.cache_resource 
def init_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",          
        password="root123", 
        database="echostream_db"
    )

def run_query(query, params=None):
    conn = init_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(query, params or ())
    res = cursor.fetchall()
    cursor.close()
    return res

def run_commit(query, params=None):
    try:
        conn = init_connection()
        cursor = conn.cursor()
        cursor.execute(query, params or ())
        conn.commit()
        cursor.close()
        return True
    except mysql.connector.Error as err:
        st.error(f"Database Error: {err}")
        return False

# --- 2. Sidebar ---
st.sidebar.markdown("<h1>EchoStream</h1>", unsafe_allow_html=True)
page = st.sidebar.selectbox("", ["User View", "Admin View"], label_visibility="collapsed")

st.sidebar.markdown("""
<div class="group-box">
    <strong>Project Group</strong><br>
    • Anjali, Archana, Nitya, Pranati, Sanjana, Zainab
</div>
""", unsafe_allow_html=True)

# --- 3. User View ---
if page == "User View":
    st.title("My EchoStream Profile")
    
    users = run_query("SELECT User_ID, Username FROM users")
    selected_user = st.selectbox("Switch User Profile:", [u['Username'] for u in users])
    u_id = next(u['User_ID'] for u in users if u['Username'] == selected_user)

    tab_lib, tab_play, tab_manage = st.tabs(["Albums & Discovery", "My Playlists & Likes", "Manage Playlists"])

    with tab_lib:
        st.subheader("Music Library")
        albums = run_query("SELECT al.Album_ID, al.Title, a.Name as Artist FROM album al JOIN artist a ON al.Artist_ID = a.Artist_ID")
        for alb in albums:
            with st.expander(f"💿 {alb['Title']} — {alb['Artist']}"):
                tracks = run_query("SELECT Track_ID, Title, Duration FROM track WHERE Album_ID = %s", (alb['Album_ID'],))
                for t in tracks:
                    c1, c2, c3 = st.columns([3, 1, 1])
                    c1.write(f"🎵 {t['Title']}")
                    if c2.button("Like", key=f"like_{t['Track_ID']}_{alb['Album_ID']}"):
                        run_commit("INSERT IGNORE INTO user_likes (User_ID, Track_ID) VALUES (%s, %s)", (u_id, t['Track_ID']))
                        st.toast(f"Liked {t['Title']}!")
                    if c3.button("➕ Playlist", key=f"padd_{t['Track_ID']}_{alb['Album_ID']}"):
                    # This saves the song name into the app's 'memory' (session_state)
                        st.session_state['auto_select_track'] = t['Title']
                        st.toast(f"Selected '{t['Title']}'! Go to Manage Playlists to add it.")

    with tab_play:
        col_l, col_r = st.columns(2)
        with col_l:
            st.subheader("Your Liked Songs")
            likes = run_query("SELECT t.Track_ID, t.Title FROM track t JOIN user_likes ul ON t.Track_ID = ul.Track_ID WHERE ul.User_ID = %s", (u_id,))
            if likes:
                for song in likes:
                    c_name, c_btn = st.columns([3, 1])
                    c_name.write(f"❤️ {song['Title']}")
                    if c_btn.button("Remove", key=f"rem_lk_{song['Track_ID']}"):
                        run_commit("DELETE FROM user_likes WHERE User_ID = %s AND Track_ID = %s", (u_id, song['Track_ID']))
                        st.rerun()
            else:
                st.info("No liked songs yet.")
        
        with col_r:
            st.subheader("Your Playlists")
            u_playlists = run_query("SELECT Playlist_ID, Title FROM playlist WHERE User_ID = %s", (u_id,))
            if u_playlists:
                sel_p_view = st.selectbox("Select Playlist to View:", [p['Title'] for p in u_playlists])
                pid_view = next(p['Playlist_ID'] for p in u_playlists if p['Title'] == sel_p_view)
                p_details = run_query("""
                    SELECT pt.Position_Number as Pos, t.Title, t.Duration 
                    FROM playlist_tracks pt JOIN track t ON pt.Track_ID = t.Track_ID 
                    WHERE pt.Playlist_ID = %s ORDER BY pt.Position_Number
                """, (pid_view,))
                st.dataframe(pd.DataFrame(p_details), use_container_width=True, hide_index=True)

    with tab_manage:
        st.subheader("Playlist Controls")
        with st.form("create_p"):
            new_p_name = st.text_input("New Playlist Title")
            if st.form_submit_button("Create Playlist"):
                run_commit("INSERT INTO playlist (Title, User_ID) VALUES (%s, %s)", (new_p_name, u_id))
                st.rerun()

        u_playlists = run_query("SELECT Playlist_ID, Title FROM playlist WHERE User_ID = %s", (u_id,))
        if u_playlists:
            p_map = {p['Title']: p['Playlist_ID'] for p in u_playlists}
            target_p = st.selectbox("Select Playlist to Edit", list(p_map.keys()))
            
            c_add, c_move = st.columns(2)
            with c_add:
                st.write("**Add a Song**")
                all_t = run_query("SELECT Track_ID, Title FROM track")
                t_map = {t['Title']: t['Track_ID'] for t in all_t}
                default_song = 0
                if 'auto_select_track' in st.session_state:
                    try:
                        # Find the index of the song saved in memory
                        default_song = list(t_map.keys()).index(st.session_state['auto_select_track'])
                    except ValueError:
                        default_song = 0

                # The 'index' parameter tells Streamlit which song to pre-select
                sel_t_add = st.selectbox("Select Song", list(t_map.keys()), index=default_song)
                # -------------------------------------------------------------
                pos_add = st.number_input("Position", min_value=1, step=1)
                if st.button("Add to Playlist"):
                    success = run_commit("INSERT INTO playlist_tracks (Playlist_ID, Position_Number, Track_ID) VALUES (%s, %s, %s)", (p_map[target_p], pos_add, t_map[sel_t_add]))
                    if success:
                        st.success("Added!")
                        st.rerun()

            with c_move:
                st.write("**Rearrange Order**")
                f_pos = st.number_input("From Position", min_value=1)
                t_pos = st.number_input("To Position", min_value=1)
                if st.button("Swap Positions"):
                    pid = p_map[target_p]
                    run_commit("UPDATE playlist_tracks SET Position_Number = 9999 WHERE Playlist_ID = %s AND Position_Number = %s", (pid, f_pos))
                    run_commit("UPDATE playlist_tracks SET Position_Number = %s WHERE Playlist_ID = %s AND Position_Number = %s", (f_pos, pid, t_pos))
                    run_commit("UPDATE playlist_tracks SET Position_Number = %s WHERE Playlist_ID = %s AND Position_Number = 9999", (t_pos, pid))
                    st.rerun()

            # --- Change: Added logic to handle repeating tracks by Position_Number ---
            st.divider()
            with st.expander(" Remove Song from Playlist"):
                current_p_tracks = run_query("""
                    SELECT pt.Position_Number, t.Title 
                    FROM playlist_tracks pt JOIN track t ON pt.Track_ID = t.Track_ID 
                    WHERE pt.Playlist_ID = %s
                """, (p_map[target_p],))
                
                if current_p_tracks:
                    track_to_rem = st.selectbox("Select Song to Remove", [f"Pos {tr['Position_Number']}: {tr['Title']}" for tr in current_p_tracks])
                    if st.button("Remove from Position"):
                        pos_to_del = int(track_to_rem.split("Pos ")[1].split(":")[0])
                        # Delete strictly by position to handle duplicate songs
                        run_commit("DELETE FROM playlist_tracks WHERE Playlist_ID = %s AND Position_Number = %s", (p_map[target_p], pos_to_del))
                        st.success("Track removed!")
                        st.rerun()

        st.divider()
        with st.expander("Delete a Playlist"):
            u_playlists = run_query("SELECT Playlist_ID, Title FROM playlist WHERE User_ID = %s", (u_id,))
            if u_playlists:
                p_to_del_map = {p['Title']: p['Playlist_ID'] for p in u_playlists}
                target_del = st.selectbox("Choose Playlist to Permanently Delete", list(p_to_del_map.keys()))
                if st.button("Confirm Deletion", key="del_playlist_btn"):
                    success = run_commit("DELETE FROM playlist WHERE Playlist_ID = %s", (p_to_del_map[target_del],))
                    if success:
                        st.success(f"Playlist '{target_del}' deleted!")
                        st.rerun()

# --- 4. Admin View ---
elif page == "Admin View":
    st.title("Admin & Artist Dashboard")
    tab1, tab2, tab3, tab4 = st.tabs(["Add Artist", "Add Album & Tracks", "Update Subscription", "Delete Records"])

    with tab1:
        st.subheader("Add New Artist")
        with st.form("add_artist"):
            a_name = st.text_input("Name")
            a_bio = st.text_area("Bio")
            if st.form_submit_button("Save Artist"):
                run_commit("INSERT INTO artist (Name, Bio) VALUES (%s, %s)", (a_name, a_bio))
                st.success("Artist Created!")

    with tab2:
        st.subheader("Artist Music Manager")
        artists = run_query("SELECT Artist_ID, Name FROM artist")
        sel_art = st.selectbox("Artist", [f"{a['Name']} (ID:{a['Artist_ID']})" for a in artists])
        aid = int(sel_art.split("ID:")[1].replace(")", ""))
        c_alb, c_trk = st.columns(2)
        with c_alb:
            st.write("**Create Album**")
            alb_t = st.text_input("Album Name")
            alb_y = st.number_input("Year", min_value=1888, value=2026)
            if st.button("Save Album"):
                run_commit("INSERT INTO album (Title, Release_Year, Artist_ID) VALUES (%s, %s, %s)", (alb_t, alb_y, aid))
        with c_trk:
            st.write("**Add Track to Album**")
            albs = run_query("SELECT Album_ID, Title FROM album WHERE Artist_ID = %s", (aid,))
            if albs:
                target_alb = st.selectbox("Select Album", [f"{al['Title']} (ID:{al['Album_ID']})" for al in albs])
                albid = int(target_alb.split("ID:")[1].replace(")", ""))
                trk_t = st.text_input("Track Title")
                trk_d = st.number_input("Duration", min_value=1)
                gens = run_query("SELECT Genre_ID, Genre_Name FROM genre")
                gid = st.selectbox("Genre", [g['Genre_Name'] for g in gens])
                gid_val = next(g['Genre_ID'] for g in gens if g['Genre_Name'] == gid)
                if st.button("Save Track"):
                    run_commit("INSERT INTO track (Title, Duration, Album_ID, Artist_ID, Genre_ID) VALUES (%s, %s, %s, %s, %s)", (trk_t, trk_d, albid, aid, gid_val))

    with tab3:
        st.subheader("Update Subscription")
        subs = run_query("SELECT u.Username, s.User_ID, s.Plan_Type FROM users u JOIN subscription s ON u.User_ID = s.User_ID")
        if subs:
            s_map = {f"{s['Username']} ({s['Plan_Type']})": s['User_ID'] for s in subs}
            sel_s = st.selectbox("Select User", list(s_map.keys()))
            new_p = st.selectbox("New Plan", ["Free", "Student", "Premium"])
            if st.button("Update Plan"):
                run_commit("UPDATE subscription SET Plan_Type = %s WHERE User_ID = %s", (new_p, s_map[sel_s]))
                st.success("Updated!")

    with tab4:
        st.subheader("Delete Track")
        all_tracks = run_query("SELECT Track_ID, Title FROM track")
        if all_tracks:
            t_map = {f"{t['Title']} (ID:{t['Track_ID']})": t['Track_ID'] for t in all_tracks}
            del_t = st.selectbox("Track to Delete", list(t_map.keys()))
            if st.button("Permanently Delete"):
                run_commit("DELETE FROM track WHERE Track_ID = %s", (t_map[del_t],))
                st.rerun()

        st.divider()
        st.subheader("Delete User Account")
        st.warning("This action is irreversible. It will also cascade-delete their subscription, playlists, and liked songs.")
        all_users_list = run_query("SELECT User_ID, Username FROM users")
        if all_users_list:
            u_del_dict = {f"{u['Username']} (ID:{u['User_ID']})": u['User_ID'] for u in all_users_list}
            selected_u_del = st.selectbox("Select User to Remove:", list(u_del_dict.keys()))
            if st.button("Permanently Delete User", key="confirm_user_delete"):
                uid_to_delete = u_del_dict[selected_u_del]
                success = run_commit("DELETE FROM users WHERE User_ID = %s", (uid_to_delete,))
                if success:
                    st.success(f"User '{selected_u_del.split(' (')[0]}' and all their data have been wiped from the system.")
                    st.rerun()