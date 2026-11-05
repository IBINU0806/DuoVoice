# Tạo GitHub submission riêng

Chạy tại thư mục `OneVoice_DuoVoice_C.T.L.B.T_Submission`, sau khi tạo repo GitHub mới.
Repo nhóm giữ remote của nhóm; folder submission đồng bộ ngày 05/11 không được
push vào repo nhóm. Khi tạo repo nộp, đặt **Private** và chỉ cấp quyền cho thành
viên nhóm cùng **saigonaihub** theo Brief cập nhật 29/10. Chữ “Public source
repository” còn trong template cũ không thay thế cập nhật này.

```powershell
git init
git lfs install
git add .gitattributes .gitignore
git add .
git status --short
git lfs ls-files
git commit -m "Prepare OneVoice Phase 3 offline submission"
git branch -M main
git remote add origin https://github.com/USERNAME/REPO_SUBMISSION.git
git push -u origin main
```

Đối chiếu quyền truy cập và tài khoản BGK với brief hiện hành trong `reference/`.
Trước khi push, kiểm tra không có `myenv/`, cache, credentials hay NLLB nguyên khối
trong staged files. Transport part, model và wheel phải được Git LFS quản lý.
Hạn mức LFS của tài khoản cần đủ cho payload thực tế ghi trong `PACKAGE_MANIFEST.json`.

Sau khi push, clone vào thư mục mới, chạy `git lfs pull`, `setup_offline.bat`,
`verify_submission.bat`, `test_system.py` và replay hai chiều theo README.
Kiểm tra microphone, loa và video thật trên thiết bị bàn giao.
Không dùng `git add -f` cho file đang bị ignore.
