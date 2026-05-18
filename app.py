import os
import json
import re
import google.generativeai as genai
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

try:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY tidak ditemukan atau kosong di file .env")
    genai.configure(api_key=api_key)
except Exception as e:
    print(f"Error saat konfigurasi Gemini: {e}")

model = genai.GenerativeModel('gemini-2.5-flash')

@app.route('/')
def index():
    """Menampilkan halaman utama (index.html)."""
    return render_template('index.html')

@app.route('/generate-resep', methods=['POST'])
def generate_resep():
    """Menerima permintaan pencarian, bertanya ke Gemini, dan mengembalikan hasil resep."""
    try:
        data = request.get_json()
        if not data or 'query' not in data or not data['query'].strip():
            return jsonify({'error': 'Kata kunci pencarian tidak boleh kosong'}), 400

        search_query = data['query']

        prompt = f"""
        Anda adalah seorang chef ahli. Berikan 3 resep paling relevan dan populer untuk "{search_query}".

        Untuk setiap resep, berikan informasi dalam struktur JSON yang ketat. Strukturnya harus berupa sebuah array (list) dari objek.
        Setiap objek harus memiliki key berikut:
        - "id": nomor urut resep (1, 2, 3).
        - "nama_resep": Nama dari resep tersebut.
        - "deskripsi": Deskripsi singkat (2-3 kalimat) yang menggugah selera.
        - "gambar_url": Sebuah URL gambar yang relevan dan berkualitas tinggi dari Unsplash (gunakan format https://images.unsplash.com/photo-...).
        - "bahan": Sebuah array of string berisi daftar bahan.
        - "langkah_langkah": Sebuah array of string berisi instruksi cara memasak.

        Pastikan jawaban HANYA berupa JSON array yang valid tanpa teks atau penjelasan lain di luar JSON.
        """

        response = model.generate_content(prompt)
        
        cleaned_text = re.sub(r'^```json\s*|\s*```$', '', response.text.strip(), flags=re.MULTILINE)
        
        resep_list = json.loads(cleaned_text)
        
        return jsonify(resep_list)

    except Exception as e:
        print(f"Terjadi error spesifik di dalam generate_resep: {e}")
        return jsonify({'error': f'Maaf, terjadi kesalahan di server saat memproses resep.'}), 500

@app.route('/sesuaikan-porsi', methods=['POST'])
def sesuaikan_porsi():
    """Menerima resep asli dan porsi baru, lalu meminta AI untuk menghitung ulang bahan."""
    try:
        data = request.get_json()
        resep_asli = data.get('resep_asli')
        porsi_baru = data.get('porsi_baru')

        if not resep_asli or not porsi_baru:
            return jsonify({'error': 'Data resep atau porsi baru tidak lengkap'}), 400

        prompt = f"""
        Anda adalah seorang asisten koki yang sangat teliti.
        Tugas Anda adalah menyesuaikan daftar bahan dari sebuah resep untuk porsi yang berbeda.

        Ini adalah resep aslinya:
        Nama Resep: {resep_asli['nama_resep']}
        Bahan Asli: {', '.join(resep_asli['bahan'])}

        Permintaan baru:
        Tolong sesuaikan takaran bahan dari resep di atas untuk porsi "{porsi_baru}".

        PENTING:
        - Hitung ulang semua takaran bahan secara proporsional.
        - Jika sebuah bahan tidak memiliki takaran (contoh: "garam secukupnya"), biarkan apa adanya.
        - Berikan jawaban HANYA dalam format JSON yang berisi satu key "bahan_baru" yang nilainya adalah sebuah array of string.
        - Jangan sertakan nama resep, deskripsi, atau langkah-langkah dalam jawabanmu.

        Contoh format jawaban yang benar:
        {{
          "bahan_baru": ["250 gr ayam", "3 siung bawang putih", "garam secukupnya"]
        }}
        """

        response = model.generate_content(prompt)
        cleaned_text = re.sub(r'^```json\s*|\s*```$', '', response.text.strip(), flags=re.MULTILINE)

        hasil_penyesuaian = json.loads(cleaned_text)

        return jsonify(hasil_penyesuaian)

    except Exception as e:
        print(f"Terjadi error spesifik di dalam sesuaikan_porsi: {e}")
        return jsonify({'error': f'Maaf, AI gagal menghitung ulang porsi.'}), 500


if __name__ == '__main__':
    app.run(debug=True)