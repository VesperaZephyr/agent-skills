import sys,unittest,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from book_project import project
from reference_plan import plan
from audit_latex import audit
from audit_bare_references import mask_tex,scan
from source_intake import load_ocr
import pymupdf

class ReviewTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)
        self.main=self.root/'main.tex'
    def write(self,name,text):
        p=self.root/name
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_text(text,encoding='utf8')
        return p
    def test_missing_blocks(self):
        path=self.write('m.json','{"pages":[{"page_idx":0}]}')
        with pymupdf.open() as doc:
            page=doc.new_page()
            log=[]
            self.assertEqual(load_ocr(path,1,doc,log),('mineru',[[]]))
            self.assertEqual(log,[1])
            page.draw_line((20,20),(40,40))
            with self.assertRaisesRegex(ValueError,'physical page 1'):
                load_ocr(path,1,doc)
        self.assertNotIn('blocks',path.read_text())
        with self.assertRaisesRegex(ValueError,'original PDF'):
            load_ocr(path,1)
    def test_wrapped(self):
        self.write('book.cls',r'\newcommand{\CUchapterfile}[2]{\InputIfFileExists{#2}{}{}}')
        c=self.write('chapters/ch00.tex','body')
        self.write('main.tex',r'\documentclass{book}\CUchapterfile{0}{chapters/ch00.tex}')
        files,_,issues,_=project(self.main)
        self.assertIn(c.resolve(),files)
        self.assertEqual(issues,[])
        self.write('main.tex',r'\Unknown{chapters/ch00.tex}')
        self.assertTrue(project(self.main)[2])
        self.write('mathtranslation-audit.json',json.dumps({'inputs':{'Unknown':1},'required':['chapters/ch00.tex']}))
        self.assertFalse(project(self.main)[2])
    def test_mask(self):
        t=r'\sourceref{ex:3.1}{例~\textbf{3.1}} 引理 A.4 与 A.2 中 (b)'
        self.assertEqual(len(mask_tex(t)),len(t))
        self.assertEqual([r['text'] for r in scan(self.main,t)],['引理 A.4','A.2','(b)'])
        self.assertNotIn('3.1',mask_tex(r'\myLink{x}{3.1}',{'myLink':2}))
    def test_role(self):
        self.write('main.tex',r'\label{stmt:3.1}\sourceref{stmt:3.1}{公式 (3.1)} \sourceref{answer:2.a}{第~65~页} \ref{stmt:3.1} 引理 A.4')
        errors,warnings=audit(self.root,entry='main.tex')
        self.assertTrue(any('object type mismatch' in e for e in errors))
        self.assertTrue(any('answer:2.a' in e for e in errors))
        self.assertTrue(any('A.4' in w for w in warnings))
    def test_same_number(self):
        self.write('main.tex',r'\begin{example}\label{x}\end{example}\begin{equation}\label{e}\end{equation}例 3.1 和公式 (3.1)')
        self.write('main.aux',r'\newlabel{x}{{3.1}{5}}\newlabel{e}{{3.1}{6}}')
        self.assertEqual([r['label'] for r in plan(self.main,None,False,None)['rows']],['x','e'])
    def test_aj(self):
        self.write('main.tex',r'\documentclass[fontsetup=fonts]{AJbook}')
        self.write('AJbook.cls',r'\input{\@AJ@fontsetup}')
        f=self.write('fonts.tex','font')
        self.assertIn(f.resolve(),project(self.main)[0])
    def test_stale_pdf(self):
        from check_pdf_link_snapshot import check
        f=self.root/'sample.pdf'
        with pymupdf.open() as doc:
            doc.new_page()
            doc.save(f)
        report=check(f,dict(pdf_pages=550,named_pdf_annotations=5064))
        self.assertTrue(any("pdf_pages" in line for line in report["issues"]))
        self.assertTrue(any("no named" in line for line in report["issues"]))
    def test_generated(self):
        self.write('main.tex',r'\providecommand{\figmark}[1]{\label{fig:#1}}\figmark{3.1}\sourceref{fig:3.1}{图 3.1}')
        self.assertEqual(audit(self.root,entry='main.tex'),([],[]))
