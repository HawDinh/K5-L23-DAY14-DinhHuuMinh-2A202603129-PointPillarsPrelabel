# Báo cáo Day 14 — Đinh Hữu Minh — 2A202603129

- Mã học viên dùng với `--student`: `2A202603129`
- `seed_tag` trong `frames_A.txt`: `393590736f`

## 1. Dự đoán trước sweep (bước 5b)

Ghi **trước** khi chạy `scripts/pp_sweep.py`, rồi commit và push ngay (lịch sử commit là bằng chứng thời điểm viết). Không sửa phần này sau khi có kết quả.

- Tham số tôi nghĩ giảm công sửa nhiều nhất: tăng `score_thr` từ 0,1 lên khoảng 0,3. Với `min_points`, tôi muốn giữ nguyên hoặc thử tăng nhẹ lên 5 để lọc hộp nhiễu.
- Vì sao: khi rà tập A, tôi thấy khá nhiều hộp thừa nên dự đoán tăng ngưỡng độ tin cậy sẽ giảm số hộp phải xóa. Tuy nhiên, hai thay đổi này có thể làm sót thêm vật thật, đặc biệt người và xe hai bánh ở xa có ít điểm LiDAR, nên cần đối chiếu tổng chi phí sau sweep. Đây là dự đoán trước khi có kết quả sweep, chưa phải cấu hình tối ưu đã được xác nhận.

## 2. Tập A: sửa tay và tune

| Cấu hình | Xóa | Thêm | Sửa | Chi phí |
|---|---:|---:|---:|---:|
| Gốc | 44 | 20 | 6 | 36,2 |
| `best_config.json` | | | | |

- Tham số đã đổi trong `best_config.json`: ...
- Kết quả leave-one-out (dán các dòng `scripts/pp_sweep.py` in ra): ...
- Cấu hình có ổn định trên từng frame không? Vì sao tôi vẫn chọn (hoặc không chọn) nó: ...

## 3. Trước/sau (bước 8)

![so sánh](../../d14_2A202603129/compare/<frame>.jpg)

- `scripts/pp_compare.py` báo giảm (hoặc tăng) ...% công sửa trên tập A.
- Dự đoán ở mục 1 đúng hay sai? Giải thích bằng số box xóa/thêm/sửa: ...

## 4. Tập B

Số đo từ `scripts/pp_prelabel.py --frames d14_2A202603129/frames_B.txt --config d14_2A202603129/best_config.json --gt d14_2A202603129/ref_B.json`:

| Xóa | Thêm | Sửa | Chi phí |
|---:|---:|---:|---:|
| | | | |

- Loại box tốn công sửa nhất ở tập B: ...

## 5. Giới hạn

- Nêu ít nhất 2 giới hạn (ví dụ: chỉ 3 frame tune; model KITTI không có Truck/Bus; chi phí là công thức, chưa phải thời gian sửa thật): ...
