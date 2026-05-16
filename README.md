# Real-Time Traffic Density Detection (Traffdec)

Proyek ini adalah sistem deteksi kepadatan lalu lintas waktu nyata (real-time) berbasis visi komputer. Sistem ini dirancang untuk beroperasi di lingkungan komputasi tepi (edge computing) menggunakan perangkat Orange Pi (CPU Inference), memanfaatkan model deteksi objek YOLOv8 dan kerangka kerja web Flask untuk pemantauan terpusat.

Catatan Penting: Berkas model terlatih (seperti `yolov8n.pt`) sengaja tidak disertakan dalam repositori ini untuk meminimalkan ukuran repositori. Pengguna dapat mengunduh model dasar secara otomatis saat pertama kali menjalankan skrip YOLOv8.

## Arsitektur Sistem dan Fungsionalitas Utama

Sistem mendeteksi kendaraan secara langsung dari aliran video (HLS, RTSP, atau format stream lainnya) dan menghitung persentase kepadatan jalan.

1. Deteksi Kendaraan (YOLOv8)
Sistem menggunakan model YOLOv8 (format `.pt`) untuk melakukan inferensi pada setiap bingkai video. Model ini secara khusus dikonfigurasi untuk hanya memproses kelas kendaraan bermotor (mobil, sepeda motor, bus, dan truk) guna meningkatkan efisiensi pemrosesan pada perangkat tepi.

2. Komputasi Kepadatan dan Region of Interest (ROI)
Sistem menghitung persentase kepadatan berdasarkan area persimpangan antara kotak pembatas (bounding box) kendaraan yang terdeteksi dengan area pantau (Region of Interest / ROI) yang ditentukan. Jika tidak ada ROI spesifik yang diatur, sistem akan menggunakan keseluruhan dimensi bingkai video.

3. Klasifikasi Status Lalu Lintas
Sistem mengklasifikasikan status kepadatan menjadi tiga tingkatan:
* AMAN: Kepadatan di bawah 20 persen.
* SEDIKIT PADAT: Kepadatan antara 20 persen hingga 50 persen.
* MACET: Kepadatan di atas 50 persen.

4. Multi-Kamera dan Multithreading
Sistem mendukung konfigurasi banyak kamera secara bersamaan melalui berkas `cameras.yaml`. Setiap aliran kamera diproses menggunakan sistem threading terpisah (app.engine worker) agar tidak membebani proses peladen web utama (Flask).

## Implementasi Edge Computing pada Orange Pi

Proyek ini secara khusus disesuaikan agar berjalan optimal pada perangkat Orange Pi atau sejenisnya. Mengingat perangkat komputasi tepi umumnya memiliki spesifikasi yang terbatas, proses inferensi dijalankan secara langsung pada CPU (`device="cpu"`). Nilai Target FPS dan resolusi pemrosesan (imgsz=640) dapat disesuaikan pada berkas konfigurasi untuk menjaga keseimbangan antara akurasi deteksi dan beban komputasi perangkat keras.

## Struktur Repositori

* `hls_realtime_yolo.py`: Skrip mandiri untuk pengujian inferensi deteksi kepadatan langsung dari satu URL aliran video.
* `run_node.py`: Titik masuk utama peladen web, mengeksekusi antarmuka Flask beserta modul proses latar belakang (worker) untuk kamera.
* `config.py`: Modul untuk memuat variabel lingkungan dan mengatur konfigurasi parameter pendeteksian.
* `cameras.yaml`: Berkas konfigurasi untuk menentukan detail kamera, termasuk penamaan, URL streaming, dan koordinat area pantau (ROI).
* `app/`: Direktori yang memuat konfigurasi rute antarmuka (Flask) dan mesin pengolahan aliran video.
* `templates/` dan `static/`: Komponen antarmuka pengguna berbasis HTML, CSS, dan aset visual pelengkap.

## Prasyarat dan Pemasangan

Sistem ini membutuhkan Python untuk dijalankan. Sangat disarankan untuk menggunakan virtual environment agar modul Python yang digunakan tidak saling tumpang tindih dengan proyek lain.

Pasang seluruh pustaka yang diperlukan:

```bash
pip install -r requirements.txt
```

Atur konfigurasi pendeteksian pada variabel lingkungan (`.env`):
* `MODEL_TYPE`: Tipe ekstensi model (contoh: `pt`).
* `MODEL_PATH`: Lokasi direktori berkas model (contoh: `models/yolov8n.pt`).
* `CONF_THRESHOLD`: Nilai ambang batas deteksi objek.
* `TARGET_FPS`: Target bingkai per detik untuk pemrosesan inferensi.
* `STREAM_URL`: URL aliran video apabila ingin menjalankan pengujian skrip tunggal.

## Cara Menjalankan Aplikasi

1. Pastikan seluruh pustaka telah terpasang dengan benar.
2. Unduh model YOLOv8 (misalnya `yolov8n.pt`) dan letakkan pada direktori `models/`.
3. Konfigurasikan daftar kamera dan URL streaming pada berkas `cameras.yaml`.
4. Jalankan aplikasi peladen utama menggunakan perintah:
```bash
python run_node.py
```
5. Akses dasbor pemantauan melalui peramban web pada alamat IP perangkat Orange Pi sesuai dengan porta yang diatur (nilai baku: `http://0.0.0.0:5000`).
