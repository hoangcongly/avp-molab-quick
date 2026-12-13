# Hướng dẫn cho người làm phim trong Xưởng phim

Viết ngày 13/12/2026. Dành cho người trực tiếp thao tác: sửa phim trên máy mình, đưa việc nặng lên molab, nhận kết quả về.

## 0. Đọc trước ba điều

1. **Chưa có bước nào chạy thật trên GPU của molab.** Phần trên máy (xưởng, chỉnh sửa, xuất file, nhận gói) đã kiểm thử bằng dữ liệu giả. Lần chạy đầu trên molab gần như chắc chắn sẽ có lỗi. Việc của bạn ở lần đầu là chạy thử 3 cảnh và gửi lại lỗi (mục 8), chưa phải làm cả phim.
2. **Bạn là người bấm chạy trên molab.** Xưởng không gửi lệnh nào tới molab và không tự chạy gì trên đó. Không dùng công cụ tự động để bấm thay.
3. **Molab xóa mọi file khi phiên tắt** (tối đa 12 giờ một phiên, 90 phút không thao tác thì tắt). Kết quả phải về máy trước khi tắt phiên, và mỗi phiên mới phải tải lại model.

Kịch bản phim mẫu A001 là bản nháp do AI viết, chưa đối chiếu nguồn. Video làm ra lúc này là bản thử chất lượng, chưa phải bản để đăng. Một số model đang dùng có giấy phép chỉ cho thử nghiệm.

## 1. Cài đặt một lần

Cần: Windows 10/11, Python 3.11 hoặc 3.12 (đã thử trên 3.11), Git, trình duyệt Chrome hoặc Edge, khoảng 1 GB đĩa trống cho công cụ và thêm chỗ cho kết quả phim (một phim đủ clip có thể vài GB).

Mở PowerShell rồi chạy lần lượt:

```
git clone https://github.com/hoangcongly/avp-molab-quick
cd avp-molab-quick
python -m venv .venv
.venv\Scripts\pip install pillow imageio-ffmpeg
```

Gói `imageio-ffmpeg` mang theo sẵn ffmpeg, không cần cài ffmpeg riêng.

Kiểm tra nhanh (không bắt buộc, cần cài thêm `marimo numpy soundfile`):

```
.venv\Scripts\pip install marimo numpy soundfile
.venv\Scripts\python tests\studio_test.py
```

Dòng cuối phải là `ALL STUDIO TESTS PASSED`.

## 2. Mở và tắt xưởng

```
.venv\Scripts\python studio.py --open
```

- Trình duyệt mở `http://127.0.0.1:8765/`. Giữ cửa sổ PowerShell mở trong lúc làm.
- Tắt: bấm Ctrl+C trong cửa sổ đó, hoặc đóng nó.
- Mọi thay đổi lưu tự động vào thư mục `films\` cạnh `studio.py`. Dòng dưới cùng của màn hình ghi "Lưu tại films/…" khi đã lưu.
- Nếu trang hiện chữ bằng font khác lúc không có mạng thì không sao: trang lấy font từ Google Fonts, mất mạng thì dùng font của Windows.

Phim A001 có sẵn trong công cụ. Kết quả và các chỉnh sửa trên máy của người khác **không** nằm trên GitHub; muốn làm tiếp từ đó thì chép cả thư mục `films\` của máy kia sang.

## 3. Các trang

| Trang | Làm gì ở đó |
|---|---|
| Tổng quan | Tiến độ sản xuất, ước tính thời gian chạy cả phim, cấu trúc phim |
| Kịch bản | Sửa từng câu lời kể, cách đọc, khoảng nghỉ, hiệu ứng |
| Phân cảnh | Xem mọi cảnh dạng lưới hoặc bảng; bấm một cảnh để mở bảng bên phải |
| Dựng | Xem thử theo trục thời gian, mở công cụ chỉnh clip và tranh |
| Âm thanh | Giọng kể, cách đọc tên riêng, trộn lại, nhạc từng phần |
| Mỹ thuật | Phong cách, bảng màu, nhân vật, đạo cụ |
| Chạy máy | Theo dõi molab, hàng đợi và xuất nguồn, model, các lần chạy, đồng bộ |
| Kiểm tra | Chấm phim theo bộ quy tắc nghề |
| Xuất bản | Bản xem thử, ảnh bìa, phụ đề, thông tin đăng |

Bấm tên phim ở góc trên bên trái để đổi phim hoặc về danh sách phim. Tạo phim mới bằng nút **Phim mới** ở danh sách.

## 4. Một vòng làm việc

### Bước 1 - Sửa nội dung trên máy

- Sửa lời kể ở **Kịch bản**, phong cách và nhân vật ở **Mỹ thuật**, giọng và nhạc ở **Âm thanh**.
- Ở **Phân cảnh**, bấm một cảnh. Bảng bên phải có ba thẻ:
  - **Nội dung**: lời tả tranh, chuyển động, ghi chú cho đạo diễn AI.
  - **Clip**: công cụ chỉnh clip và nút xếp hàng tạo lại clip.
  - **Tranh**: công cụ chỉnh tranh, thay tranh bằng ảnh của bạn, nút xếp hàng vẽ lại.

### Bước 2 - Xếp việc cho molab

Vào **Chạy máy → Hàng đợi và xuất nguồn**:

- Lần đầu: bấm **Thử nhanh 3 cảnh**. Đây là cách rẻ nhất để biết đường chạy có thông không.
- Khi đã thông: bấm **Cả phim**, hoặc xếp từng cảnh từ thẻ Clip/Tranh của cảnh đó.
- Cột bên phải cho ước tính thời gian của đúng hàng đợi này. Dòng có chấm xanh là số đo thật từ lần chạy trước; dòng còn lại là ước tính.
- Nếu có dòng cảnh báo màu vàng (ví dụ thiếu lời tả tranh), sửa trước khi xuất.
- Phim đã có kết quả từ phiên trước: bấm **Ghi gói thư viện** ở cuối trang này trước khi lên molab (xem Bước 4, ý 6). Gói gom bản đang dùng của mọi tranh, clip kèm tiếng, nhạc và giọng kể, để phiên mới không phải làm lại.

### Bước 3 - Xuất file nguồn

Bấm **Xuất nguồn cho molab** → **Xuất file nguồn**. Bạn nhận một file `MÃ_molab_s001.py` (lần sau là `s002`…).

- Nếu trình duyệt hỏi có giữ file `.py` không, chọn **Giữ**.
- File cũng nằm sẵn ở `films\<phim>\source\` (nút **Mở thư mục source**).
- File này là notebook đầy đủ, bên trong đã có phim, hàng đợi và các tranh đang dùng. Không cần gửi kèm file nào khác.

### Bước 4 - Chạy trên molab (tự tay)

1. Đăng nhập molab bằng tài khoản của bạn và đưa file `.py` vừa xuất vào một notebook, theo cách đội vẫn dùng. Cách chắc chắn dùng được là mở notebook qua đường dẫn GitHub; cách tải thẳng file từ máy lên chưa được kiểm ở đây.
2. Bấm **notebook specs** trên thanh tiêu đề và bật GPU. Mặc định notebook không có GPU.
3. (Một lần cho mỗi notebook, nếu muốn kết quả tự về) mở bảng **Secrets**, thêm dòng `AVP_SYNC=gdrive:AVP_sync`. Xem mục 5.
4. Chạy các ô từ trên xuống. Ô **0b** hiện dòng "Phim đóng sẵn trong file này (nguồn `s001`…)": kiểm tra đúng phim và đúng bản mình vừa xuất.
5. Ở ô **0d**, nếu dùng Google Drive: bấm **Đăng nhập Google Drive cho phiên này** và tự đăng nhập.
6. Phim đã có kết quả từ phiên trước: ở ô **0e**, bấm **Lấy lại kết quả của các phiên trước**. Notebook lấy gói thư viện của xưởng ở nơi đồng bộ (hoặc, nếu chưa ghi gói, các gói kết quả cũ ở đó) và đưa lại giọng đọc, tranh, clip, nhạc. Không dùng đồng bộ thì kéo file `MÃ_thu_vien_*.zip` (trong `films\<phim>\exports\`) vào thư mục `avp_full/library_in` qua bảng Files của molab rồi bấm nút. Bước này chỉ đọc tranh, clip, âm thanh; nó không nhận lệnh nào.
7. Nếu hàng đợi dài (cả phim): tìm ô số **Chạy tối đa (phút) mỗi lần bấm** ở mục 5 của notebook. Mặc định là 90 phút; hết số phút này notebook dừng tạo clip và phải bấm chạy lại để làm tiếp phần còn thiếu. Với cả phim, đặt lên 300-600.
8. Ở ô **0c**, bấm **▶ Chạy trọn gói hàng đợi từ Frontend**. Nút này chạy đúng những việc đã xếp, theo thứ tự: giọng đọc (nếu chưa có hoặc được yêu cầu đọc lại), tranh, clip, soạn lại nhạc các phần đã chọn, trộn âm thanh, tăng nét bằng model (nếu đã chọn ở trang Model), dựng bản 1080p và kiểm tra. Bảng kiểm tra hiện ngay dưới nút.
9. Đừng đóng tab và đừng để máy ngủ trong lúc chạy.

Các nút đánh số (1, 3, 5a, 5b, 6, 6a, 7a, 7) phía dưới là đường chạy tay từng bước, dùng khi muốn chạy riêng một bước.

### Bước 5 - Nhận kết quả

- Có đồng bộ Drive: gói kết quả tự về, không phải làm gì. Trang **Chạy máy → Theo dõi** hiện tiến độ, tốc độ, thời gian còn lại, lỗi.
- Không có đồng bộ: kéo xuống ô **8. Tải về**, bấm **Gói kết quả cho Frontend**. File `MÃ_ket_qua_frontend.zip` rơi vào Downloads và xưởng tự nhặt (chỉ sao chép, không xóa file gốc). Cũng có thể kéo thả file `.zip` vào **Chạy máy → Các lần chạy**.
- **Tải gói về trước khi tắt phiên molab.** Tắt rồi là mất.

### Bước 6 - Duyệt và chỉnh

- Xem ở **Phân cảnh** và **Dựng**. Mỗi cảnh giữ mọi bản đã làm; mục "Các bản đã có" cho chọn bản đang dùng.
- Việc nhẹ thì chỉnh ngay trên máy (mục 6). Cảnh hỏng thì xếp hàng làm lại rồi quay về Bước 3. Lần xuất sau chỉ mang những việc mới xếp, không làm lại cả phim.
- Trước phiên molab kế tiếp: **Chạy máy → Hàng đợi và xuất nguồn → Ghi gói thư viện**. Ghi lại mỗi khi nhận kết quả mới hoặc đổi bản đang dùng; gói mới thay gói cũ.

### Những thứ riêng của từng phim (đi theo file nguồn)

| Thứ | Ở đâu trong xưởng |
|---|---|
| Tiếng nền của từng phần (không có, ngoài trời, mưa, gió, trong nhà) | **Âm thanh → Nhạc nền**, cột Tiếng nền |
| Soạn lại nhạc của riêng một phần | **Âm thanh → Nhạc nền**, nút **Soạn lại** cạnh đoạn nhạc |
| Hiệu ứng âm thanh riêng (file của bạn, dưới 4 MB, máy trộn dùng 15 giây đầu) | **Âm thanh → Hiệu ứng riêng của phim này**; gắn vào câu ở **Kịch bản** bằng ô "+ hiệu ứng" |
| Chất liệu hình dùng trong kịch bản từng clip | **Mỹ thuật → Phong cách hình ảnh** |
| Buộc đọc lại giọng kể | **Âm thanh → Đọc lại cả phim** |
| Tăng nét bằng model khi dựng 1080p (thử nghiệm, mặc định tắt) | **Chạy máy → Model → Hoàn thiện hình** |

## 5. Để kết quả tự về máy qua Google Drive

1. Cài **Google Drive cho máy tính** và đăng nhập bằng tài khoản Drive của bạn.
2. Trong notebook trên molab: bảng Secrets có `AVP_SYNC=gdrive:AVP_sync`, rồi bấm nút đăng nhập ở ô 0d. Dùng cùng tài khoản Drive ở bước 1.
3. Trong xưởng: **Chạy máy → Đồng bộ**, điền đường dẫn thư mục đó trên máy, ví dụ `G:\My Drive\AVP_sync`.

Notebook ghi `MÃ\status.json` khoảng 20 giây một lần và `MÃ\results\*.zip` sau mỗi 6 clip hoặc 10 phút, và khi xong.

Chưa kiểm: việc đăng nhập Drive trong notebook trên molab có chạy được không, có phải đăng nhập lại mỗi phiên không, và Drive kéo file mới về máy chậm bao lâu. Quyền mà bước đăng nhập xin là toàn bộ Drive của tài khoản đó; nên dùng một tài khoản Drive riêng cho việc này. Nếu Drive trục trặc, dùng cách tải gói `.zip` ở Bước 5.

## 6. Chỉnh ngay trên máy (không cần molab)

| Thứ | Công cụ | Ở đâu |
|---|---|---|
| Clip | cắt đầu, cắt cuối, tốc độ, chạy ngược, phóng, lệch khung, lật, độ sáng, tương phản, đậm màu, lạnh/ấm, khử nhiễu, làm nét, mờ vào/ra, âm lượng, khớp độ dài cảnh | Thẻ **Clip** của cảnh |
| Tranh | phóng, lệch khung, xoay, lật, màu, làm mờ, làm nét, tối bốn góc, thay bằng ảnh của bạn | Thẻ **Tranh** của cảnh |
| Âm thanh | mức giọng, nhạc, tiếng nền và hiệu ứng, tiếng cảnh; tắt từng rãnh; nhạc vào dần; nhạc tự lùi khi có giọng; dùng file nhạc của bạn; **dựng lại tiếng cảnh từ các clip đang dùng**; âm lượng được đo rồi chỉnh về đích (−14 LUFS) | Trang **Âm thanh** → Trộn lại |
| Gói thư viện | gom bản đang dùng của tranh, clip kèm tiếng, nhạc, giọng kể cho phiên molab sau | **Chạy máy → Hàng đợi và xuất nguồn** |
| Bản xem thử | dựng 540p hoặc 720p từ những gì đang có | Trang **Dựng** hoặc **Xuất bản** |

- Kéo thanh trượt là xem trước ngay; bấm **Áp dụng** mới tạo file. Mỗi lần áp dụng là một bản mới trong `films\<phim>\local\`, bản gốc từ molab không đổi.
- Muốn bỏ bản chỉnh: chọn lại bản molab trong "Các bản đã có".
- Bản xem thử trên máy cắt thẳng, không có chuyển mờ và phụ đề. Bản chính 1080p làm trên molab.

## 7. Thời gian chạy (ước tính, chưa đo)

Cho phim A001: 96 cảnh, Pika 768p, mỗi cảnh một clip.

| Việc | Thời gian |
|---|---|
| Thử nhanh 3 cảnh ở phiên mới | 25 - 80 phút, phần lớn là tải model |
| Cả phim, phiên mới | 2,6 - 5,3 giờ |
| Trong đó tải và nạp model (khoảng 208 GB) | 21 - 84 phút |

Tăng nét bằng model (nếu bật): thêm khoảng 1,6 - 4,8 giờ cho 96 clip và 17 GB tải về. Con số này suy từ số đo của tác giả model trên máy khác, chưa đo ở đây; hãy thử với vài clip trước.

Một phiên molab tối đa 12 giờ nên cả phim vừa một phiên nếu không gặp lỗi (không tính tăng nét). Nhớ nâng ô "Chạy tối đa (phút) mỗi lần bấm" (mặc định 90) trước khi chạy cả phim. Sau gói kết quả đầu tiên, xưởng thay các con số này bằng số đo thật.

## 8. Khi có lỗi

Gửi lại đủ bốn thứ:

1. Tên ô bị lỗi (ví dụ "5. clips" hoặc "0d").
2. Nguyên văn lỗi. Nếu ô hiện khối bắt đầu bằng `COPY THIS BACK` thì chép nguyên khối đó.
3. File nguồn đang chạy là bản nào (`s001`, `s002`…; ô 0b có ghi).
4. Ảnh chụp trang **Chạy máy → Theo dõi** nếu đang dùng đồng bộ.

Xử lý tại chỗ:

- Sửa xong thì bấm lại nút của ô đó; những gì đã tạo trong phiên vẫn còn và không làm lại.
- Ô báo thiếu gói: bấm **(Dự phòng) Cài gói còn thiếu** rồi chạy lại.
- Kernel chết khi nạp model: ghi lại chết ở ô nào, sau bao lâu, rồi gửi lại. Đừng thử đi thử lại nhiều lần.
- Xưởng không nhận gói: kiểm tra tên file có dạng `MÃ_ket_qua….zip`, hoặc kéo thả file vào **Chạy máy → Các lần chạy**.

## 9. Giới hạn cần biết

- Một phiên molab mới bắt đầu với đĩa trống. Muốn trộn và dựng 1080p cho cả phim ở phiên đó, phải bấm nút ở ô 0e trước (Bước 4, ý 6). Bước lấy lại này đã được kiểm trên máy bằng dữ liệu giả, **chưa chạy trên molab**; nếu nó trục trặc, cách chắc chắn vẫn là làm tới bước dựng 1080p trong cùng một phiên.
- Giọng kể được lấy lại nguyên vẹn (kèm bản không nén) nên độ dài các cảnh không đổi giữa các phiên. Chỉ khi sửa câu chữ, cách đọc tên riêng, đổi giọng, hoặc bấm "Đọc lại cả phim" thì giọng mới được đọc lại; khi đó clip của những cảnh đổi độ dài phải tạo lại.
- Tiếng cảnh dựng lại trên máy nối các clip bằng cắt thẳng có làm mềm; bản của molab chồng nửa giây giữa hai clip. Tiếng nền và hiệu ứng trong bản trộn lại trên máy vẫn là của lần trộn gần nhất trên molab.
- Bản tăng nét bằng model chỉ nằm trên đĩa của phiên molab; phiên mới phải tăng nét lại.
- Phim mới chưa điền câu tả phong cách ở trang Mỹ thuật sẽ bị notebook dùng phong cách của A001. Xưởng có cảnh báo khi xuất.
- Nhạc tổng hợp bằng code (lựa chọn dự phòng) và 13 hiệu ứng có sẵn là một bộ cố định; phim khác A001 mặc định không có tiếng nền cho tới khi bạn chọn.

## 10. Thư mục của một phim

```
films\MÃ_ten-phim\
  film.json      kịch bản, lựa chọn, hàng đợi, các bản chỉnh (lưu tự động)
  source\        file nguồn đã xuất cho molab: MÃ_molab_s001.py, s002…
  inbox\         gói .zip đã nhận (giữ nguyên) và status.json mới nhất
  runs\          kết quả từng phiên molab: rNNN_ngày-giờ\pNN\
  local\         tranh, clip, bản trộn đã chỉnh trên máy này; audio\sfx\ là hiệu ứng riêng của phim
  exports\       bản xem thử dựng trên máy này, gói thư viện MÃ_thu_vien_*.zip
  history\       bản chụp film.json mỗi ngày
```

Không sửa tay trong `runs\` và `inbox\`. Muốn sao lưu một phim, chép cả thư mục của nó.
