import subprocess

# نصب از requirements.txt اگر فایل وجود دارد
try:
    subprocess.check_call(["pip", "install", "-r", "requirements.txt"])
except FileNotFoundError:
    print("requirements.txt not found!")

# تنظیمات گیت
subprocess.run(["git", "config", "user.name", "iMaBoLi"])
subprocess.run(["git", "config", "user.email", "imabolii@gmail.com"])
