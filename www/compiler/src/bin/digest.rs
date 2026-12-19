//! Reads world paths from standard input and prints one digest line for each.
//!   digest LIB < worlds.txt
use std::io::BufRead;

fn main() {
    let lib = std::env::args().nth(1).expect("the library folder");
    std::panic::set_hook(Box::new(|_| {}));
    for world in std::io::stdin().lock().lines().map_while(Result::ok) {
        let line = std::panic::catch_unwind(|| via_play::digest(&world, &lib)).unwrap_or_else(|_| "STOPPED".into());
        println!("{world}\t{line}");
    }
}
