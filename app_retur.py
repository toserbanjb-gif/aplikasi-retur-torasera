            use_container_width=True
        )

        edited_df_sup = st.data_editor(
            df_sup_view,
            column_config={
                "id": st.column_config.NumberColumn("ID", width="small", disabled=True),
                "no_urut": st.column_config.NumberColumn("No Urut", width="small"),
                "nama_supplier": st.column_config.TextColumn("Nama Supplier", width="large"),
                "tagihan": st.column_config.NumberColumn("Tagihan (Rp)", format="Rp %d", width="medium"),
                "jenis_pajak": st.column_config.TextColumn("Jenis Pajak", width="small"),
                "sistem_bayar": st.column_config.TextColumn("Sistem Bayar", width="medium"),
                "jatuh_tempo": st.column_config.DateColumn("Jatuh Tempo", width="medium"),
            },
            disabled=["id"],
            hide_index=True,
            use_container_width=True,
            key="editor_tabel_supplier"
        )

        if st.button("Simpan Perubahan Supplier", type="primary"):
            count_upd_sup = 0
            for _, row in edited_df_sup.iterrows():
                orig_row = df_sup_view.loc[df_sup_view["id"] == row["id"]]
                if not orig_row.empty:
                    orig = orig_row.iloc[0]
                    try:
                        if (
                            str(row["nama_supplier"]) != str(orig.get("nama_supplier", "")) or
                            float(row["tagihan"]) != float(orig.get("tagihan", 0) or 0) or
                            str(row["sistem_bayar"]) != str(orig.get("sistem_bayar", ""))
                        ):
                            # update only allowed fields
                            supabase.table("data_supplier").update({
                                "nama_supplier": str(row["nama_supplier"]),
                                "tagihan": float(row["tagihan"]),
                                "sistem_bayar": str(row["sistem_bayar"])
                            }).eq("id", int(row["id"])).execute()
                            count_upd_sup += 1
                    except Exception as e:
                        st.error(f"Gagal memperbarui supplier ID {row['id']}: {e}")
            if count_upd_sup > 0:
                st.success(f"Berhasil memperbarui {count_upd_sup} data supplier!")
                st.rerun()
            else:
                st.info("Tidak ada perubahan data supplier.")
    else:
        st.info("Belum ada data supplier.")

# ==========================================
# MENU 5: LAPORAN
# ==========================================
elif menu_pilihan == "Laporan":
    st.markdown("Pusat Laporan & Analisis Data")
    st.markdown("<p class='small-muted' style='margin-top:-10px'>Analisis visual mendalam terkait performa retur, akumulasi tagihan supplier, dan tren pembelian.</p>", unsafe_allow_html=True)

    df_lap_retur = ambil_data_retur()
    df_lap_sup = ambil_data_supplier()

    tab_l1, tab_l2 = st.tabs(["Analisis Retur", "Analisis Tagihan Supplier"])

    with tab_l1:
        st.markdown("Top Supplier Berdasarkan Nilai Retur")
        if not df_lap_retur.empty and "total" in df_lap_retur.columns:
            df_grouped_retur = df_lap_retur.groupby("supplier")["total"].sum().reset_index().sort_values(by="total", ascending=False).head(10)
            fig_bar_ret = px.bar(df_grouped_retur, x="supplier", y="total", title="10 Supplier dengan Nilai Retur Terbesar", text_auto=",", template=plotly_template)
            fig_bar_ret.update_layout(xaxis_title=None, yaxis_title="Total (Rp)", margin=dict(t=40,b=30,l=10,r=10))
            st.plotly_chart(fig_bar_ret, use_container_width=True)
        else:
            st.info("Data retur belum mencukupi.")

    with tab_l2:
        st.markdown("Top Supplier Berdasarkan Tagihan Terbesar")
        if not df_lap_sup.empty and "tagihan" in df_lap_sup.columns:
            df_grouped_sup = df_lap_sup.sort_values(by="tagihan", ascending=False).head(10)
            fig_bar_sup = px.bar(df_grouped_sup, x="nama_supplier", y="tagihan", title="10 Supplier dengan Tagihan Tertinggi", text_auto=",", template=plotly_template)
            fig_bar_sup.update_layout(xaxis_title=None, yaxis_title="Tagihan (Rp)", margin=dict(t=40,b=30,l=10,r=10))
            st.plotly_chart(fig_bar_sup, use_container_width=True)
        else:
            st.info("Data supplier belum mencukupi.")

# ==========================================
# MENU 6: PENGATURAN
# ==========================================
elif menu_pilihan == "Pengaturan":
    st.markdown("Pengaturan Sistem")
    st.markdown("<p class='small-muted' style='margin-top:-10px'>Konfigurasi akun, informasi toko, dan preferensi aplikasi.</p>", unsafe_allow_html=True)

    st.markdown("Profil Toko")
    st.text_input("Nama Toko", value="Toserba Nurja Berkah", disabled=True)
    st.text_input("Lokasi / Alamat", value="Probolinggo, Jawa Timur", disabled=True)
    st.text_input("Sistem Versi", value="v2.5.0 Production", disabled=True)

    st.divider()
    st.markdown("Preferensi Tampilan")
    mode_setting = st.selectbox("Pilih Tema Utama", ["Terang", "Gelap"], index=0 if st.session_state.theme == "Terang" else 1)
    if st.button("Terapkan Tema", type="primary"):
        st.session_state.theme = "Terang" if "Terang" in mode_setting else "Gelap"
        st.success("Tema berhasil diperbarui! Silakan refresh halaman jika diperlukan.")

# ==========================================
# FOOTER LISENSI (tampil di semua menu)
# ==========================================
st.divider()
st.markdown(
    "<div style='text-align:center;font-size:12px;opacity:0.7;padding:6px 0 14px 0'>"
    "Lisensi © 2026 By <b>Ridwan Sumardi Developer</b>"
    "</div>",
    unsafe_allow_html=True,
)
