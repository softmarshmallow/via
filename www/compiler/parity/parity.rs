use std::io::BufRead;
fn main() {
    let lib = std::env::args().nth(1).unwrap();
    std::panic::set_hook(Box::new(|_| {}));
    for l in std::io::stdin().lock().lines().map_while(Result::ok) {
        let t = std::time::Instant::now();
        let r = std::panic::catch_unwind(|| via_web::digest(&l, &lib)).unwrap_or_else(|_| "STOPPED".into());
        println!("{l}\t{r}\t{}", t.elapsed().as_millis());
    }
}
