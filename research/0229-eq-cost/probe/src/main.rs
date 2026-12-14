//! Counts the instructions each core retires over a stretch of virtual time, after a rainbow-emu script has run:
//! how much CPU a playing song costs. A sleeping core retires nothing.
//!
//! eq-cost --model mini2g --firmware <file> --disk <img> --script <file> --out <dir> --measure-ms <n>
//!
//! Prints `cpu <n>`, `cop <n>` and `i2s_frames <n>` for the stretch that follows the script.

use rainbow_emu::board::Model;
use rainbow_emu::runner::Runner;
use rainbow_emu::system::{Config, System};
use std::path::PathBuf;

fn main() -> Result<(), String> {
    let (mut model, mut firmware, mut disk, mut script, mut out, mut ms) = (Model::Mono4g, None, None, None, None, 0u64);
    let mut it = std::env::args().skip(1);
    while let Some(a) = it.next() {
        let v = it.next().ok_or(format!("{a} needs a value"))?;
        match a.as_str() {
            "--model" => model = Model::parse(&v).ok_or(format!("unknown model {v}"))?,
            "--firmware" => firmware = Some(v),
            "--disk" => disk = Some(v),
            "--script" => script = Some(v),
            "--out" => out = Some(PathBuf::from(v)),
            "--measure-ms" => ms = v.parse().map_err(|_| format!("not a number: {v}"))?,
            _ => return Err(format!("unknown option {a}")),
        }
    }
    let read = |p: Option<String>, what: &str| -> Result<Vec<u8>, String> {
        let p = p.ok_or(format!("{what} is needed"))?;
        std::fs::read(&p).map_err(|e| format!("{p}: {e}"))
    };
    let firmware = read(firmware, "--firmware")?;
    let disk = read(disk, "--disk")?;
    let text = String::from_utf8(read(script, "--script")?).map_err(|e| e.to_string())?;
    let out = out.ok_or("--out is needed")?;
    std::fs::create_dir_all(&out).map_err(|e| e.to_string())?;
    let mut sys = System::new(&Config::for_model(model), &firmware, disk)?;
    sys.ctx.quiet = true;
    {
        let mut runner = Runner::new(&mut sys, &out, u64::MAX);
        runner.run(&rainbow_emu::script::parse(&text)?)?;
    }
    let (retired, frames) = (sys.retired, sys.board.i2s.frames_played);
    let end = sys.ctx.cycles + ms * 1000 * sys.ctx.cycles_per_us;
    sys.run_to_cycle(end).map_err(|s| s.describe())?;
    println!("cpu {}", sys.retired[0] - retired[0]);
    println!("cop {}", sys.retired[1] - retired[1]);
    println!("i2s_frames {}", sys.board.i2s.frames_played - frames);
    Ok(())
}
