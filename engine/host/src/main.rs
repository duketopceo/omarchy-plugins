//! Island's engine. One JSON request per line in, one JSON reply per line out:
//! `{"id":1,"method":"fit","params":{…}}` gives `{"id":1,"result":{…}}` or
//! `{"id":1,"error":{"code":"bad_params","message":"…"}}`.

mod api;
mod sandbox;

use sandbox::Core;
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead, Read, Write};
use std::process::ExitCode;

const CORE: &[u8] = include_bytes!("../core.wasm");
const MAX_LINE: u64 = 256 * 1024;

#[derive(Deserialize)]
struct Request {
    method: String,
    #[serde(default)]
    params: Value,
}

fn failure(id: Value, code: &str, message: &str) -> Value {
    json!({ "id": id, "error": { "code": code, "message": message } })
}

fn reply(core: &mut Core, line: &[u8]) -> Value {
    let mut line: Value = match serde_json::from_slice(line) {
        Ok(line) => line,
        Err(e) => return failure(Value::Null, "bad_request", &e.to_string()),
    };
    let id = line.get_mut("id").map(Value::take).unwrap_or_default();
    let request: Request = match serde_json::from_value(line) {
        Ok(request) => request,
        Err(e) => return failure(id, "bad_request", &e.to_string()),
    };
    match api::answer(core, &request.method, request.params) {
        Ok(result) => json!({ "id": id, "result": result }),
        Err(e) => failure(id, e.code(), &e.message()),
    }
}

fn serve(core: &mut Core, mut input: impl BufRead, mut output: impl Write) -> io::Result<()> {
    let mut line = Vec::new();
    loop {
        line.clear();
        if input
            .by_ref()
            .take(MAX_LINE + 1)
            .read_until(b'\n', &mut line)?
            == 0
        {
            return Ok(());
        }
        let ended = line.last() == Some(&b'\n');
        let answer = if !ended && line.len() as u64 > MAX_LINE {
            input.skip_until(b'\n')?;
            failure(Value::Null, "too_long", "the line is over 256 KiB")
        } else if line.iter().all(u8::is_ascii_whitespace) {
            continue;
        } else {
            reply(core, &line)
        };
        writeln!(output, "{answer}")?;
        output.flush()?;
    }
}

/// `--core FILE` runs another module instead, in the same sandbox, for testing one.
fn load() -> Result<Core, String> {
    let mut args = std::env::args_os().skip(1);
    let wasm = match (args.next(), args.next(), args.next()) {
        (None, ..) => CORE.to_vec(),
        (Some(flag), Some(path), None) if flag == "--core" => {
            std::fs::read(&path).map_err(|e| format!("{}: {e}", path.display()))?
        }
        _ => return Err("usage: island-engine [--core FILE]".into()),
    };
    Core::new(&wasm).map_err(|e| e.to_string())
}

fn main() -> ExitCode {
    let mut core = match load() {
        Ok(core) => core,
        Err(e) => {
            eprintln!("island-engine: {e}");
            return ExitCode::FAILURE;
        }
    };
    match serve(&mut core, io::stdin().lock(), io::stdout().lock()) {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) if e.kind() == io::ErrorKind::BrokenPipe => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("island-engine: {e}");
            ExitCode::FAILURE
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn talk(input: &[u8]) -> Vec<Value> {
        let mut core = Core::new(CORE).unwrap();
        let mut output = Vec::new();
        serve(&mut core, input, &mut output).unwrap();
        output
            .split(|b| *b == b'\n')
            .filter(|line| !line.is_empty())
            .map(|line| serde_json::from_slice(line).unwrap())
            .collect()
    }

    const GOOD: &str =
        r#"{"id":9,"method":"room","params":{"center":100,"left":40,"right":180,"gap":10}}"#;

    #[test]
    fn a_bad_line_gets_one_error_and_the_next_line_still_works() {
        let long = "x".repeat(300 * 1024);
        let cases = [
            ("{nope", "bad_request"),
            ("\u{0}", "bad_request"),
            (long.as_str(), "too_long"),
            (r#"{"id":1,"method":"format_disk"}"#, "unknown_method"),
            (
                r#"{"id":1,"method":"room","params":{"center":"a"}}"#,
                "bad_params",
            ),
            (
                r#"{"id":1,"method":"room","params":{"center":1,"left":1,"right":1,"gap":-1}}"#,
                "bad_params",
            ),
        ];
        for (line, code) in cases {
            let replies = talk(format!("{line}\n{GOOD}\n").as_bytes());
            assert_eq!(replies.len(), 2, "{code}");
            assert_eq!(replies[0]["error"]["code"], code);
            assert_eq!(replies[1], json!({ "id": 9, "result": { "room": 100.0 } }));
        }
    }

    #[test]
    fn an_error_keeps_the_id_it_can_read() {
        for line in [r#"{"id":7,"method":5}"#, r#"{"id":7,"params":{}}"#] {
            let reply = &talk(line.as_bytes())[0];
            assert_eq!(
                (&reply["id"], &reply["error"]["code"]),
                (&json!(7), &json!("bad_request"))
            );
        }
        assert_eq!(talk(b"[1]")[0]["error"]["code"], "bad_request");
    }

    #[test]
    fn requests_that_make_no_sense_are_refused() {
        let cases = [
            r#"{"method":"repeat","params":{"every":"day","weekdays":[0],"first":1,"from":1,"limit":5}}"#,
            r#"{"method":"timer","params":{"op":"add","ms":-1,"now":0,"model":{"state":"idle","endsAt":0,"remainingMs":0,"totalMs":0,"doneUntil":0}}}"#,
            r#"{"method":"curve","params":{"x":0,"v":0,"target":700,"dt":0.001,"duration":10,"bounce":0}}"#,
        ];
        for line in cases {
            assert_eq!(
                talk(line.as_bytes())[0]["error"]["code"],
                "bad_params",
                "{line}"
            );
        }
    }

    #[test]
    fn a_last_line_without_a_newline_is_answered() {
        assert_eq!(talk(GOOD.as_bytes()).len(), 1);
    }

    #[test]
    fn no_input_and_blank_lines_give_no_output() {
        assert!(talk(b"").is_empty());
        assert!(talk(b"\n \r\n").is_empty());
    }
}
