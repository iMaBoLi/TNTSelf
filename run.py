import subprocess

try:
    subprocess.check_call(["pip", "install", "-r", "requirements.txt"])
except FileNotFoundError:
    print("requirements.txt not found!")

subprocess.run(["git", "config", "user.name", "iMaBoLi"])
subprocess.run(["git", "config", "user.email", "a83farzin@gmail.com"])
