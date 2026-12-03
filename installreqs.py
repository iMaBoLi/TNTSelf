import subprocess

subprocess.check_call(["pip", "install", "-U", "https://github.com/LonamiWebs/Telethon/archive/v1.zip", "--force-reinstall"])
with open("requirements.txt") as f:
    for line in f:
        package = line.strip()
        if not package or package.startswith("#"):
            continue
        try:
            print(f"• Installing ( {package} ) Library ...")
            subprocess.check_call(["pip", "install", package])
            print(f"• Library ( {package} ) Successfullly Installed!")
        except subprocess.CalledProcessError:
            print(f"• Failed To Install ( {package} ) Library!")
