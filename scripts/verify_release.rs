// Build-time package checks. Run from the staging directory before publication.
use std::{env, fs::File, io::{self, Read}, process::ExitCode};

const PACKAGES: [(&str, &[u8]); 7] = [
    ("01-windows.exe", b"MZ"),
    ("02-windows.zip", b"PK\x03\x04"),
    ("03-macos.zip", b"PK\x03\x04"),
    ("04-chromeos.zip", b"PK\x03\x04"),
    ("05-linux.tar.gz", b"\x1f\x8b\x08"),
    ("06-android.apk", b"PK\x03\x04"),
    ("07-ios.ipa", b"PK\x03\x04"),
];

fn check(name: &str, magic: &[u8]) -> io::Result<()> {
    let mut file = File::open(name)?;
    let mut header = [0; 4];
    file.read_exact(&mut header)?;
    if !file.metadata()?.is_file() || !header.starts_with(magic) {
        return Err(io::Error::new(io::ErrorKind::InvalidData, "invalid package header"));
    }
    Ok(())
}

fn main() -> ExitCode {
    let Some(tag) = env::args().nth(1) else { return ExitCode::FAILURE };
    for (suffix, magic) in PACKAGES {
        let name = format!("TurboSparx-{tag}-{suffix}");
        if let Err(error) = check(&name, magic) {
            eprintln!("{name} failed validation: {error}");
            return ExitCode::FAILURE;
        }
    }
    ExitCode::SUCCESS
}
