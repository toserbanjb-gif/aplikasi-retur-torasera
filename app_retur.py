                        except Exception:
                            parsed_jatuh_tempo = datetime.date.today()
                        e_jatuh_tempo = st.date_input("Tanggal Jatuh Tempo", value=parsed_jatuh_tempo)

                        stat_list = ["Belum Lunas", "Lunas", "Sebagian"]
                        stat_idx = stat_list.index(data_terpilih.get("status_lunas")) if data_terpilih.get("status_lunas") in stat_list else 0
                        e_status_lunas = st.selectbox("Status Pelunasan", stat_list, index=stat_idx, key="edit_stat")

                    # show current files (preview for images, link for PDFs)
                    st.markdown("Bukti Saat Ini")
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        if current_link_nota:
                            if str(current_link_nota).lower().endswith(".pdf"):
                                st.markdown(f"[Lihat / Unduh Bukti Nota]({current_link_nota})")
                            else:
                                try:
                                    st.image(current_link_nota, width=200, caption="Bukti Nota (saat ini)")
                                except Exception:
                                    st.markdown(f"[Lihat / Unduh Bukti Nota]({current_link_nota})")
                        else:
                            st.markdown("Tidak ada bukti nota tersimpan.")
                    with c2:
                        if current_link_bayar:
                            if str(current_link_bayar).lower().endswith(".pdf"):
                                st.markdown(f"[Lihat / Unduh Bukti Pembayaran]({current_link_bayar})")
                            else:
                                try:
                                    st.image(current_link_bayar, width=200, caption="Bukti Pembayaran (saat ini)")
                                except Exception:
                                    st.markdown(f"[Lihat / Unduh Bukti Pembayaran]({current_link_bayar})")
                        else:
                            st.markdown("Tidak ada bukti pembayaran tersimpan.")
                    with c3:
                        if current_link_faktur_pajak:
                            if str(current_link_faktur_pajak).lower().endswith(".pdf"):
                                st.markdown(f"[Lihat / Unduh Faktur Pajak]({current_link_faktur_pajak})")
                            else:
                                try:
                                    st.image(current_link_faktur_pajak, width=200, caption="Faktur Pajak (saat ini)")
                                except Exception:
                                    st.markdown(f"[Lihat / Unduh Faktur Pajak]({current_link_faktur_pajak})")
                        else:
                            st.markdown("Tidak ada faktur pajak tersimpan.")

                    st.markdown("---")
                    st.markdown("Upload Bukti Baru (opsional)")
                    uu1, uu2, uu3 = st.columns([1,1,1])
                    with uu1:
                        e_file_nota = st.file_uploader("Upload Bukti Nota (png/jpg/pdf) - opsional", type=["png", "jpg", "jpeg", "pdf"], key="edit_up_nota")
                    with uu2:
                        e_file_bayar = st.file_uploader("Upload Bukti Pembayaran (png/jpg/pdf) - opsional", type=["png", "jpg", "jpeg", "pdf"], key="edit_up_bayar")
                    with uu3:
                        e_file_faktur_pajak = st.file_uploader("Upload Faktur Pajak (png/jpg/pdf) - opsional", type=["png", "jpg", "jpeg", "pdf"], key="edit_up_faktur_pajak")

                    btn_col1, btn_col2 = st.columns(2)
                    with btn_col1:
                        submit_update = st.form_submit_button("Update / Simpan Perubahan", type="primary", use_container_width=True)
                    with btn_col2:
                        submit_delete = st.form_submit_button("Hapus Data Ini", type="secondary", use_container_width=True)

                    if submit_update:
                        try:
                            public_url_nota = current_link_nota or ""
                            public_url_bayar = current_link_bayar or ""
                            public_url_faktur_pajak = current_link_faktur_pajak or ""
                            timestamp_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                            safe_invoice = str(e_invoice).replace("/", "_")

                            if e_file_nota is not None:
                                ext_nota = e_file_nota.name.split(".")[-1]
                                name_nota = f"nota_{timestamp_str}_{safe_invoice}.{ext_nota}"
                                supabase.storage.from_("bukti_pembelian").upload(
                                    path=name_nota,
                                    file=e_file_nota.getvalue(),
                                    file_options={"content-type": e_file_nota.type}
                                )
                                res_nota = supabase.storage.from_("bukti_pembelian").get_public_url(name_nota)
                                public_url_nota = extract_public_url(res_nota)

                            if e_file_bayar is not None:
                                ext_bayar = e_file_bayar.name.split(".")[-1]
                                name_bayar = f"bayar_{timestamp_str}_{safe_invoice}.{ext_bayar}"
                                supabase.storage.from_("bukti_pembelian").upload(
                                    path=name_bayar,
                                    file=e_file_bayar.getvalue(),
                                    file_options={"content-type": e_file_bayar.type}
                                )
                                res_bayar = supabase.storage.from_("bukti_pembelian").get_public_url(name_bayar)
                                public_url_bayar = extract_public_url(res_bayar)

                            if e_file_faktur_pajak is not None:
                                ext_fp = e_file_faktur_pajak.name.split(".")[-1]
                                name_fp = f"faktur_pajak_{timestamp_str}_{safe_invoice}.{ext_fp}"
                                supabase.storage.from_("bukti_pembelian").upload(
                                    path=name_fp,
                                    file=e_file_faktur_pajak.getvalue(),
                                    file_options={"content-type": e_file_faktur_pajak.type}
                                )
                                res_fp = supabase.storage.from_("bukti_pembelian").get_public_url(name_fp)
                                public_url_faktur_pajak = extract_public_url(res_fp)

                            payload_update = {
                                "no_invoice": str(e_invoice),
                                "nama_supplier": str(e_supplier),
                                "total_tagihan": float(e_tagihan),
                                "tgl_datang": str(e_tgl_datang),
                                "jatuh_tempo": str(e_jatuh_tempo),
                                "status_lunas": str(e_status_lunas),
                                "link_foto": str(public_url_nota),
                                "link_bayar": str(public_url_bayar),
                                "link_faktur_pajak": str(public_url_faktur_pajak),
                                "jenis_pajak": str(e_jenis_pajak)
                            }

                            success_upd, resp_upd = update_with_optional_columns("data_pembelian", payload_update, "id", selected_id)
                            if success_upd:
                                st.success("Data pembelian berhasil diperbarui!")
                                st.rerun()
                            else:
                                st.warning(str(resp_upd))
                                st.rerun()
                        except Exception as e:
                            st.error(f"Gagal mengupdate data: {e}")

                    if submit_delete:
                        try:
                            supabase.table("data_pembelian").delete().eq("id", selected_id).execute()
                            st.success("Data pembelian berhasil dihapus!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Gagal menghapus data: {e}")

    st.divider()
    st.markdown("Daftar Invoice & Pembelian Masuk")

    # --- FILTER PENCARIAN & TABEL VIEW ---
    fc_inv1, fc_inv2, fc_inv3 = st.columns(3)
    with fc_inv1:
        cari_inv = st.text_input("Cari (No Invoice / Nama Supplier)")
    with fc_inv2:
        filter_tgl_tipe = st.selectbox("Filter Berdasarkan Tanggal", ["Tanpa Filter Tanggal", "Tanggal Datang", "Jatuh Tempo"])
    with fc_inv3:
        if filter_tgl_tipe != "Tanpa Filter Tanggal":
            rentang_tgl = st.date_input("Pilih Rentang Tanggal", value=(datetime.date.today() - datetime.timedelta(days=30), datetime.date.today() + datetime.timedelta(days=30)))
        else:
            rentang_tgl = None

    df_inv_filtered = ambil_data_pembelian(cari_inv)

    if not df_inv_filtered.empty and filter_tgl_tipe != "Tanpa Filter Tanggal" and isinstance(rentang_tgl, tuple) and len(rentang_tgl) == 2:
        tgl_mulai, tgl_selesai = rentang_tgl
        kolom_target_tgl = "tgl_datang" if filter_tgl_tipe == "Tanggal Datang" else "jatuh_tempo"

        if kolom_target_tgl in df_inv_filtered.columns:
            df_inv_filtered[kolom_target_tgl] = pd.to_datetime(df_inv_filtered[kolom_target_tgl], errors="coerce").dt.date
            df_inv_filtered = df_inv_filtered[
                (df_inv_filtered[kolom_target_tgl] >= tgl_mulai) &
                (df_inv_filtered[kolom_target_tgl] <= tgl_selesai)
            ]

    if not df_inv_filtered.empty:
        st.dataframe(
            df_inv_filtered,
            column_config={
                "id": st.column_config.NumberColumn("ID", width="small"),
                "no_invoice": st.column_config.TextColumn("No Invoice", width="medium"),
                "nama_supplier": st.column_config.TextColumn("Supplier", width="large"),
                "jenis_pajak": st.column_config.TextColumn("Jenis Pajak", width="small"),
                "total_tagihan": st.column_config.NumberColumn("Total Tagihan (Rp)", format="Rp %d", width="medium"),
                "tgl_datang": st.column_config.DateColumn("Tgl Datang", width="small"),
                "jatuh_tempo": st.column_config.DateColumn("Tgl Jatuh Tempo", width="small"),
                "status_lunas": st.column_config.TextColumn("Status", width="small"),
                "link_foto": st.column_config.LinkColumn("Bukti Nota", display_text="Download Nota", width="medium"),
                "link_bayar": st.column_config.LinkColumn("Bukti Bayar", display_text="Download Bukti Bayar", width="medium"),
                "link_faktur_pajak": st.column_config.LinkColumn("Faktur Pajak", display_text="Download Faktur Pajak", width="medium"),
            },
            hide_index=True,
            use_container_width=True
        )

        grand_total_nilai = df_inv_filtered["total_tagihan"].sum() if "total_tagihan" in df_inv_filtered.columns else 0
        col_gt1, col_gt2 = st.columns([2, 1])
        with col_gt2:
            st.markdown(f"<div class='metric-card'><div class='card-title'>Grand Total Tagihan</div><div style='font-size:18px;font-weight:700'>{format_rp(grand_total_nilai)}</div></div>", unsafe_allow_html=True)
    else:
        st.info("Tidak ada data pembelian tercatat yang sesuai dengan filter.")

# ==========================================
# MENU 4: DATA SUPPLIER
# ==========================================
elif menu_pilihan == "Data Supplier":
