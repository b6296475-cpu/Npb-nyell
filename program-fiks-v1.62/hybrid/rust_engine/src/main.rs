use std::env;
use std::io::{self, Read, Write};
use std::process;

fn choose_delimiter(text: &str, mode: &str) -> char {
    match mode {
        "tab" => '\t',
        "semicolon" => ';',
        "comma" => ',',
        _ => {
            let first = text.split('\n').next().unwrap_or("").trim_end_matches('\r');
            if first.matches(';').count() > first.matches(',').count() { ';' } else { ',' }
        }
    }
}

/// Mirrors the application's parseCSV() semantics:
/// - escaped double quotes are unescaped
/// - quoted newlines are kept inside a field
/// - CR before an unquoted newline is removed
/// - empty physical lines are retained; a final all-empty row is omitted
fn slice_chars(chars: &[char], start: usize, end: usize) -> String {
    if start >= end || start >= chars.len() {
        return String::new();
    }
    let bounded_end = end.min(chars.len());
    chars[start..bounded_end].iter().collect()
}

fn parse_csv_compatible(input: &str, delimiter: char) -> Vec<Vec<String>> {
    let text = input.strip_prefix('\u{feff}').unwrap_or(input);
    let chars: Vec<char> = text.chars().collect();
    let size = chars.len();

    let mut rows: Vec<Vec<String>> = Vec::new();
    let mut row: Vec<String> = Vec::new();
    let mut field_start = 0usize;
    let mut i = 0usize;
    let mut quoted = false;
    let mut quote_seen = false;
    let mut buffer = String::new();

    while i < size {
        let ch = chars[i];
        if quoted {
            if ch == '"' {
                if i + 1 < size && chars[i + 1] == '"' {
                    buffer.push_str(&slice_chars(&chars, field_start, i + 1));
                    field_start = i + 2;
                    i += 1;
                } else {
                    buffer.push_str(&slice_chars(&chars, field_start, i));
                    quoted = false;
                    field_start = i + 1;
                }
            }
        } else if ch == '"' {
            buffer.push_str(&slice_chars(&chars, field_start, i));
            quoted = true;
            quote_seen = true;
            field_start = i + 1;
        } else if ch == delimiter {
            let value = if quote_seen {
                let mut value = std::mem::take(&mut buffer);
                if i > field_start {
                    value.push_str(&slice_chars(&chars, field_start, i));
                }
                quote_seen = false;
                value
            } else {
                slice_chars(&chars, field_start, i)
            };
            row.push(value);
            field_start = i + 1;
        } else if ch == '\n' {
            let mut line_end = i;
            if line_end > field_start && chars[line_end - 1] == '\r' {
                line_end -= 1;
            }
            let value = if quote_seen {
                let mut value = std::mem::take(&mut buffer);
                if line_end > field_start {
                    value.push_str(&slice_chars(&chars, field_start, line_end));
                }
                quote_seen = false;
                value
            } else {
                slice_chars(&chars, field_start, line_end)
            };
            row.push(value);
            rows.push(std::mem::take(&mut row));
            field_start = i + 1;
        }
        i += 1;
    }

    let mut final_end = size;
    if final_end > field_start && chars[final_end - 1] == '\r' {
        final_end -= 1;
    }
    let final_value = if quote_seen {
        let mut value = std::mem::take(&mut buffer);
        if final_end > field_start {
            value.push_str(&slice_chars(&chars, field_start, final_end));
        }
        value
    } else {
        slice_chars(&chars, field_start, final_end)
    };
    row.push(final_value);
    if row.iter().any(|value| !value.is_empty()) {
        rows.push(row);
    }
    rows
}

fn json_string(value: &str, output: &mut String) {
    output.push('"');
    for ch in value.chars() {
        match ch {
            '"' => output.push_str("\\\""),
            '\\' => output.push_str("\\\\"),
            '\n' => output.push_str("\\n"),
            '\r' => output.push_str("\\r"),
            '\t' => output.push_str("\\t"),
            '\u{08}' => output.push_str("\\b"),
            '\u{0c}' => output.push_str("\\f"),
            c if (c as u32) < 0x20 => {
                output.push_str(&format!("\\u{:04x}", c as u32));
            }
            c => output.push(c),
        }
    }
    output.push('"');
}

fn encode_rows(rows: &[Vec<String>]) -> String {
    let mut out = String::from("{\"rows\":[");
    for (ri, row) in rows.iter().enumerate() {
        if ri > 0 { out.push(','); }
        out.push('[');
        for (ci, value) in row.iter().enumerate() {
            if ci > 0 { out.push(','); }
            json_string(value, &mut out);
        }
        out.push(']');
    }
    out.push_str("],\"engine\":\"rust\"}");
    out
}

fn run() -> Result<(), String> {
    let mode = env::args().nth(1).unwrap_or_else(|| "auto".to_string());
    if !["auto", "comma", "semicolon", "tab"].contains(&mode.as_str()) {
        return Err("Delimiter mode tidak valid.".to_string());
    }

    let mut bytes = Vec::new();
    io::stdin().read_to_end(&mut bytes).map_err(|e| format!("Gagal membaca input: {e}"))?;
    let text = String::from_utf8_lossy(&bytes);
    let delimiter = choose_delimiter(&text, &mode);
    let rows = parse_csv_compatible(&text, delimiter);
    let output = encode_rows(&rows);
    let stdout = io::stdout();
    let mut handle = stdout.lock();
    handle.write_all(output.as_bytes()).map_err(|e| format!("Gagal menulis hasil: {e}"))?;
    handle.flush().map_err(|e| format!("Gagal flush hasil: {e}"))?;
    Ok(())
}

fn main() {
    if let Err(error) = run() {
        eprintln!("{error}");
        process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_quoted_commas_and_escaped_quotes() {
        let rows = parse_csv_compatible("A,B\n\"x,y\",\"say \"\"hi\"\"\"\n", ',');
        assert_eq!(rows, vec![
            vec!["A".to_string(), "B".to_string()],
            vec!["x,y".to_string(), "say \"hi\"".to_string()],
        ]);
    }

    #[test]
    fn preserves_newlines_inside_quotes_and_blank_lines() {
        let rows = parse_csv_compatible("A,B\n\n\"x\ny\",z\n", ',');
        assert_eq!(rows.len(), 3);
        assert_eq!(rows[1], vec!["".to_string()]);
        assert_eq!(rows[2], vec!["x\ny".to_string(), "z".to_string()]);
    }

    #[test]
    fn detects_semicolon_and_strips_bom() {
        let text = "\u{feff}A;B\n1;2\n";
        let delimiter = choose_delimiter(text, "auto");
        let rows = parse_csv_compatible(text, delimiter);
        assert_eq!(rows[0], vec!["A".to_string(), "B".to_string()]);
        assert_eq!(rows[1], vec!["1".to_string(), "2".to_string()]);
    }

    #[test]
    fn does_not_keep_final_empty_row() {
        let rows = parse_csv_compatible("A,B\n1,2\n", ',');
        assert_eq!(rows.len(), 2);
    }
}
