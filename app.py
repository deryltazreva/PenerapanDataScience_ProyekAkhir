"""Skrining risiko dropout untuk pembimbing akademik Jaya Jaya Institut."""

import logging
import math
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st


MODEL_PATH = Path(__file__).resolve().parent / "model" / "dropout.joblib"
LOGGER = logging.getLogger(__name__)

FEATURES = {
    "admission": "Admission grade",
    "prior_grade": "Previous qualification (grade)",
    "tuition": "Tuition fees up to date",
    "debtor": "Debtor",
    "scholarship": "Scholarship holder",
    "enrolled": "Curricular units 1st sem (enrolled)",
    "approved": "Curricular units 1st sem (approved)",
    "grade": "Curricular units 1st sem (grade)",
    "without_eval": "Curricular units 1st sem (without evaluations)",
}
EXAMPLES = {
    "Contoh A": (145.0, 148.0, True, False, True, 6, 6, 15.0, 0),
    "Contoh B": (121.0, 118.0, False, True, False, 6, 1, 10.0, 2),
    "Kosongkan": (None,) * len(FEATURES),
}


@st.cache_resource
def load_model(path, modified_at):
    """Muat artefak lokal dan perbarui cache saat berkas diganti."""
    artifact = joblib.load(path)
    threshold = float(artifact["threshold"])
    estimator = artifact["estimator"]
    positive_class = list(estimator.classes_).index(1)
    if not 0 < threshold < 1:
        raise ValueError("Ambang model harus berada antara 0 dan 1.")
    return estimator, threshold, positive_class


def set_example(values):
    st.session_state.update(dict(zip(FEATURES, values, strict=True)))
    st.session_state.pop("screening_result", None)
    st.session_state.pop("screening_error", None)


def yes_no(label, key, help_text=None):
    st.radio(
        label,
        options=(True, False),
        index=None,
        format_func=lambda value: "Ya" if value else "Tidak",
        horizontal=True,
        key=key,
        help=help_text,
    )


def render_form():
    with st.form("screening"):
        st.subheader("Rekap semester 1")
        enrolled, approved = st.columns(2)
        with enrolled:
            st.number_input("Mata kuliah yang diambil", min_value=0, value=None, step=1, key="enrolled")
        with approved:
            st.number_input("Mata kuliah yang lulus", min_value=0, value=None, step=1, key="approved")
        grade, without_eval = st.columns(2)
        with grade:
            st.number_input("Rata-rata nilai semester 1 (0–20)", 0.0, 20.0, None, 0.1, key="grade")
        with without_eval:
            st.number_input("Mata kuliah tanpa evaluasi", min_value=0, value=None, step=1, key="without_eval")

        st.subheader("Nilai saat masuk")
        admission, prior = st.columns(2)
        with admission:
            st.number_input("Nilai penerimaan (0–200)", 0.0, 200.0, None, 0.1, key="admission")
        with prior:
            st.number_input("Nilai pendidikan sebelumnya (0–200)", 0.0, 200.0, None, 0.1, key="prior_grade")

        st.subheader("Pembayaran dan beasiswa")
        tuition, debtor, scholarship = st.columns(3)
        with tuition:
            yes_no(
                "Pembayaran uang kuliah sudah lunas",
                "tuition",
                "Pilih Ya jika semua tagihan uang kuliah yang sudah jatuh tempo telah dibayar.",
            )
        with debtor:
            yes_no("Memiliki utang tercatat", "debtor")
        with scholarship:
            yes_no("Menerima beasiswa", "scholarship")
        return st.form_submit_button("Hitung risiko", type="primary", width="stretch")


def validate(values):
    if any(value is None for value in values.values()):
        return "Lengkapi semua isian sebelum menghitung risiko."
    if values["approved"] > values["enrolled"] or values["without_eval"] > values["enrolled"]:
        return "Jumlah mata kuliah lulus dan tanpa evaluasi masing-masing harus paling banyak sebesar jumlah yang diambil."
    return None


def screen():
    values = {key: st.session_state[key] for key in FEATURES}
    st.session_state.pop("screening_result", None)
    st.session_state["screening_error"] = validate(values)
    if st.session_state["screening_error"]:
        return

    try:
        estimator, threshold, positive_class = load_model(MODEL_PATH, MODEL_PATH.stat().st_mtime_ns)
        row = {
            column: int(values[key]) if isinstance(values[key], bool) else values[key]
            for key, column in FEATURES.items()
        }
        score = float(estimator.predict_proba(pd.DataFrame([row]))[0, positive_class])
        if not math.isfinite(score) or not 0 <= score <= 1:
            raise ValueError("Skor model di luar rentang yang valid.")
    except Exception:
        LOGGER.exception("Skrining gagal saat membaca artefak atau membuat prediksi.")
        st.session_state["screening_error"] = (
            "Model tidak dapat dijalankan. Hubungi pengelola aplikasi untuk memeriksa berkas model dan dependensinya."
        )
        return

    st.session_state["screening_result"] = (score, threshold, values)


def render_result(score, threshold, values):
    if score >= threshold:
        st.warning("Prioritas tindak lanjut", icon=":material/priority_high:")
    else:
        st.success("Pemantauan rutin", icon=":material/check_circle:")

    st.metric("Skor risiko dropout", f"{score:.2%}")
    st.progress(score, text=f"Ambang prioritas pendampingan · {threshold:.2%}")
    st.caption("Mahasiswa dengan skor pada atau di atas ambang diprioritaskan untuk ditinjau pembimbing.")
    st.divider()

    st.markdown("#### Tindak lanjut yang disarankan")
    if score >= threshold:
        st.write("Jadwalkan percakapan dengan mahasiswa untuk memeriksa hambatan dan menyepakati rencana pendampingan.")
    else:
        st.write("Lanjutkan pemantauan rutin dan tinjau kembali bila ada perubahan akademik atau pembayaran.")
    if values["approved"] < values["enrolled"] or values["without_eval"]:
        st.write("• Tinjau mata kuliah yang belum lulus dan cek hambatan mengikuti evaluasi.")
    if not values["tuition"] or values["debtor"]:
        st.write("• Tawarkan rujukan ke bagian keuangan untuk membahas opsi pembayaran atau bantuan.")


def render_results_panel():
    st.subheader("Hasil skrining terakhir")
    if error := st.session_state.get("screening_error"):
        st.error(error)
        return
    if result := st.session_state.get("screening_result"):
        render_result(*result)
    else:
        st.info("Isi rekap mahasiswa atau pilih contoh, lalu pilih **Hitung risiko**.")

    with st.expander("Cara menggunakan skor"):
        st.write(
            "Gunakan skor untuk menentukan siapa yang perlu dihubungi lebih dahulu. "
            "Verifikasi situasi akademik dan keuangan bersama mahasiswa sebelum mengambil tindakan. "
            "Skor model tidak menunjukkan kepastian seorang mahasiswa akan dropout."
        )
        st.write("Untuk demo publik, gunakan data fiktif tanpa nama, NIM, atau identitas lain.")


def main():
    st.set_page_config(page_title="Skrining Dropout | Jaya Jaya Institut", page_icon="🎓", layout="wide")
    st.html(
        """
        <header style="background:#123e39;color:#f8fffa;padding:2rem;border-radius:1rem;margin-bottom:1rem">
          <p style="color:#b5e1ce;font-weight:700;margin:0">Jaya Jaya Institut</p>
          <h1 style="color:#f8fffa;font-size:clamp(2rem,4vw,3rem);line-height:1.12;margin:0.35rem 0 0.6rem;padding:0">
            Skrining risiko dropout
          </h1>
          <p style="margin:0;color:#e1f5ec;max-width:47rem">
            Gunakan rekap akhir semester 1 untuk memprioritaskan pendampingan mahasiswa.
          </p>
        </header>
        """
    )
    input_panel, result_panel = st.columns([1.5, 1], gap="large")
    with input_panel:
        st.caption("Coba formulir dengan data fiktif.")
        for column, (label, values) in zip(st.columns(3), EXAMPLES.items(), strict=True):
            column.button(label, on_click=set_example, args=(values,), width="stretch")
        if render_form():
            screen()
    with result_panel:
        with st.container(border=True):
            render_results_panel()


if __name__ == "__main__":
    main()
