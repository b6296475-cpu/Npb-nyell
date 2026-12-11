import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import parse_csv_compatible


class CsvCompatibilityTests(unittest.TestCase):
    def test_simple_comma_file(self):
        self.assertEqual(
            parse_csv_compatible("A,B\n1,2\n"),
            [["A", "B"], ["1", "2"]],
        )

    def test_semicolon_detection(self):
        self.assertEqual(
            parse_csv_compatible("PLU;NAMA\n001;SABUN\n"),
            [["PLU", "NAMA"], ["001", "SABUN"]],
        )

    def test_quoted_delimiter_and_escaped_quotes(self):
        self.assertEqual(
            parse_csv_compatible('A,B\n"x,y","say ""hi"""\n'),
            [["A", "B"], ["x,y", 'say "hi"']],
        )

    def test_quoted_newline_and_blank_physical_line(self):
        self.assertEqual(
            parse_csv_compatible('A,B\n\n"x\ny",z\n'),
            [["A", "B"], [""], ["x\ny", "z"]],
        )

    def test_bom_and_carriage_returns(self):
        self.assertEqual(
            parse_csv_compatible("\ufeffA,B\r\n1,2\r\n"),
            [["A", "B"], ["1", "2"]],
        )

    def test_tab_mode(self):
        self.assertEqual(
            parse_csv_compatible("A\tB\n1\t2\n", "tab"),
            [["A", "B"], ["1", "2"]],
        )

    def test_final_empty_row_is_omitted(self):
        self.assertEqual(parse_csv_compatible("A,B\n1,2\n"), [["A", "B"], ["1", "2"]])


    def test_carriage_return_inside_closed_quote_is_preserved(self):
        self.assertEqual(
            parse_csv_compatible('A,B\n"C\r"', "comma"),
            [["A", "B"], ["C\r"]],
        )

if __name__ == "__main__":
    unittest.main()
