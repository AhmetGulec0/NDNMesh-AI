# Bağımlılıklar ve lisanslar

Host: mevcut Ubuntu-24.04 WSL, Python 3 (dashboard standart kütüphane), C++17 derleyici ve CMake. Dashboard frontend üçüncü taraf paket gerektirmez. Eğitim: PyTorch, NumPy, SentencePiece. Eğitim yeniden çalıştırılmamalıdır. Pico: mevcut Pico SDK, ARM Cortex-M33 toolchain, cyw43-driver, lwIP ve TinyUSB. Bu teslim SDK ve sanal ortam içermez; sürümler için mevcut build kayıtları referanstır, yeni sürüm kurulmadı.

llama2.c eğitim altyapısı: MIT; özgün bildirim phase2/training/LICENSE içinde korunmuştur. Kaynak: https://github.com/karpathy/llama2.c . karpathy/tinyllamas model kartı MIT lisansı belirtir: https://huggingface.co/karpathy/tinyllamas (12 Aralık 2026 kontrolü). Orijinal checkpoint SHA-256 eec953f9d0f139e894ef8996302680e64b24813c7a98425424f5c85f7cf4abb1. Yerel kanıt: results/phase2/metrics.json.

PyTorch, NumPy, SentencePiece ve Pico SDK alt bileşenleri kendi lisanslarına tabidir. Bu bağımlılıkların kurulu ikili dağıtımları SOURCE.zip içine kopyalanmadı. Kaynaklardaki mevcut telif/lisans bildirimleri korunur. Yeni NDNMesh-AI kodu için yazar tarafından ayrıca bir açık kaynak lisansı seçildiğine ilişkin kayıt bulunmadığından yeni bir lisans atanmadı. Akademik teslim amacı ve özgün üçüncü taraf lisans koşulları korunmalıdır.

Paketleme araçları: mevcut ReportLab, Pillow, pypdf/pdfium ve @oai/artifact-tool. Yeni bağımlılık kurulmadı. Proje üretim koduna bu paketler eklenmedi.
