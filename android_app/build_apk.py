from __future__ import annotations

import os
import shutil
import subprocess
import zipfile
from pathlib import Path


def run(cmd: list[str], env: dict[str, str], cwd: Path | None = None) -> None:
    print(">>", " ".join(str(c) for c in cmd))
    res = subprocess.run(cmd, env=env, cwd=str(cwd) if cwd else None, capture_output=True, text=True)
    if res.returncode != 0:
        print("STDOUT:\n", res.stdout)
        print("STDERR:\n", res.stderr)
        raise RuntimeError(f"Command failed with exit code {res.returncode}: {cmd[0]}")


def build_apk() -> Path:
    project_dir = Path(__file__).resolve().parent
    src_main = project_dir / "src" / "main"
    build_dir = project_dir / "build"
    dist_dir = project_dir.parent / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)

    if build_dir.exists():
        shutil.rmtree(build_dir)
    (build_dir / "compiled_res").mkdir(parents=True)
    (build_dir / "gen").mkdir(parents=True)
    (build_dir / "classes").mkdir(parents=True)
    (build_dir / "dex").mkdir(parents=True)

    tools_root = Path(os.environ["LOCALAPPDATA"]) / "AndroidBuildTools_XepHinh"
    jdk_dir = tools_root / "jdk17"
    sdk_dir = tools_root / "android-sdk"
    build_tools = sdk_dir / "build-tools" / "34.0.0"
    android_jar = sdk_dir / "platforms" / "android-34" / "android.jar"

    aapt2 = str(build_tools / "aapt2.exe")
    d8 = str(build_tools / "d8.bat")
    zipalign = str(build_tools / "zipalign.exe")
    apksigner = str(build_tools / "apksigner.bat")
    javac = str(jdk_dir / "bin" / "javac.exe")
    keytool = str(jdk_dir / "bin" / "keytool.exe")

    env = os.environ.copy()
    env["JAVA_HOME"] = str(jdk_dir)
    env["PATH"] = f"{jdk_dir / 'bin'};{build_tools};{env.get('PATH', '')}"

    # 1. Compile resources with aapt2
    res_dir = src_main / "res"
    flat_zip = build_dir / "compiled_res" / "res.zip"
    run([aapt2, "compile", "--dir", str(res_dir), "-o", str(flat_zip)], env)

    # 2. Link resources + AndroidManifest.xml + assets/ into base unsigned APK + R.java
    unaligned_apk = build_dir / "unaligned.apk"
    run(
        [
            aapt2,
            "link",
            "-o",
            str(unaligned_apk),
            "-I",
            str(android_jar),
            "--manifest",
            str(src_main / "AndroidManifest.xml"),
            "-A",
            str(src_main / "assets"),
            "--java",
            str(build_dir / "gen"),
            "--auto-add-overlay",
            str(flat_zip),
        ],
        env,
    )

    # 3. Compile Java sources (MainActivity.java + generated R.java) targeting Java 11
    java_files = list((src_main / "java").rglob("*.java")) + list((build_dir / "gen").rglob("*.java"))
    run(
        [
            javac,
            "-encoding",
            "UTF-8",
            "--release",
            "11",
            "-cp",
            str(android_jar),
            "-d",
            str(build_dir / "classes"),
            *[str(f) for f in java_files],
        ],
        env,
    )

    # 4. Convert .class files into Dalvik bytecode classes.dex via d8
    class_files = [str(f) for f in (build_dir / "classes").rglob("*.class")]
    run(
        [
            d8,
            "--release",
            "--min-api",
            "24",
            "--lib",
            str(android_jar),
            "--output",
            str(build_dir / "dex"),
            *class_files,
        ],
        env,
    )

    # 5. Add classes.dex to the root of unaligned.apk
    dex_file = build_dir / "dex" / "classes.dex"
    with zipfile.ZipFile(unaligned_apk, "a", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(dex_file, arcname="classes.dex")

    # 6. Align APK on 4-byte boundaries (required for Android 11+ & optimal mmap)
    aligned_apk = build_dir / "aligned.apk"
    run([zipalign, "-p", "-f", "4", str(unaligned_apk), str(aligned_apk)], env)

    # 7. Generate signing keystore if not yet created & sign with v1 + v2 + v3 schemes
    keystore = project_dir / "release-key.jks"
    if not keystore.exists():
        run(
            [
                keytool,
                "-genkeypair",
                "-v",
                "-keystore",
                str(keystore),
                "-keyalg",
                "RSA",
                "-keysize",
                "2048",
                "-validity",
                "10000",
                "-alias",
                "xephinh",
                "-storepass",
                "xephinh123",
                "-keypass",
                "xephinh123",
                "-dname",
                "CN=XepHinhTuoiTho, OU=Game, O=VibeCode, L=Hanoi, S=HN, C=VN",
            ],
            env,
        )

    final_apk = dist_dir / "XepHinhTuoiTho.apk"
    run(
        [
            apksigner,
            "sign",
            "--ks",
            str(keystore),
            "--ks-key-alias",
            "xephinh",
            "--ks-pass",
            "pass:xephinh123",
            "--key-pass",
            "pass:xephinh123",
            "--v1-signing-enabled",
            "true",
            "--v2-signing-enabled",
            "true",
            "--v3-signing-enabled",
            "true",
            "--out",
            str(final_apk),
            str(aligned_apk),
        ],
        env,
    )

    # 8. Verify APK signature & integrity
    run([apksigner, "verify", "--verbose", str(final_apk)], env)
    print(f"\nSUCCESS! Signed APK created at: {final_apk} ({final_apk.stat().st_size / 1024:.1f} KB)")
    return final_apk


if __name__ == "__main__":
    build_apk()
