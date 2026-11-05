import tempfile
import unittest
import zipfile
from pathlib import Path
from dataset_loader import BTCDatasetLoader, _read_xlsx_cells


class DatasetAlignmentTests(unittest.TestCase):
    def test_omitted_excel_cell_does_not_shift_target_into_source(self):
        xml = '''<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>
        <row r="1"><c r="A1" t="inlineStr"><is><t>ID</t></is></c>
        <c r="C1" t="inlineStr"><is><t>target</t></is></c></row>
        </sheetData></worksheet>'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sparse.xlsx"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("xl/worksheets/sheet1.xml", xml)
            self.assertEqual(_read_xlsx_cells(path), [["ID", "", "target"]])

    def test_unknown_dataset_pair_is_not_silently_vietnamese_chinese(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                BTCDatasetLoader(Path(directory)).load_samples("unknown-pair")


if __name__ == "__main__":
    unittest.main()
