"""Network-free qualification. All synthetic responses stay in temporary directories."""
from collections import Counter, defaultdict
from contextlib import ExitStack, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ockham import audition as a, models
from ockham.cases import DATA, dataset, digest, encode, records, serialize


def observation(raw, capped=False):
    return dict(raw=raw, tokens=4, prompt_sha256="1"*64, input_tokens=8,
                capped=capped, peak_bytes=128)


class Stub:
    device_info = {"gpu":"test-only","cuda":"fixture"}

    def __init__(self, directory, role):
        pass

    def answer(self, question, budget):
        return observation("ANSWER: 0")


class Dataset(unittest.TestCase):
    def test_freeze(self):
        rows = dataset()
        self.assertEqual(serialize(records()), DATA.read_bytes())
        self.assertEqual(digest(DATA.read_bytes()),
                         "cd8415ad14b5f444627bfa5e2b94ce0ecd36efd60ec714261b4908b069804bd7")
        self.assertEqual(Counter(r["category"] for r in rows), dict(
            opt=200,invariant=200,transfer=200,invalid=150,minimal=100,counterexample=100,general=50))
        self.assertEqual(len({r["question"] for r in rows}),1000)
        pairs = defaultdict(list)
        for r in rows:
            if r["pair"]:
                pairs[r["pair"]].append(r["answer"])
            self.assertIs(type(r["answer"]), int)
        self.assertEqual(len(pairs), 150)
        self.assertTrue(all(sorted(p)==[0,1] for p in pairs.values()))

    def test_parsing(self):
        for invalid in ("", "No", "ANSWER: 0.5", "ANSWER: 1\nANSWER: 2",
                        "ANSWER: 4\nor 2", "<think>\nANSWER: 1", "1 and 2"):
            self.assertIsNone(a.parse(invalid))
        self.assertEqual(a.parse("<think>ANSWER: 0</think>\nAnswer: -9"), -9)
        self.assertEqual(a.parse("  7\n"),7)

    def test_scoring(self):
        rows = dataset()
        responses = [dict(id=c["id"],elapsed_ms=1,**observation(str(c["answer"]))) for c in rows]
        report = a.score(rows,responses)
        self.assertEqual((report["totals"]["correct"],report["both_correct"]),(1000,150))
        for x in responses:
            x["raw"] = "1"
        self.assertEqual(a.score(rows,responses)["totals"]["invalid_accepted"],150)
        for x in responses:
            x["raw"] = "maybe"
        responses[0].update(capped=True,raw=str(rows[0]["answer"]))
        totals = a.score(rows,responses)["totals"]
        self.assertEqual((totals["answered"],totals["assigned"],totals["capped"],
                          totals["malformed"]),(0,1000,1,999))

    def test_routing(self):
        class Tokenizer:
            def apply_chat_template(self,messages,**kwargs):
                return messages,kwargs
        t=Tokenizer()
        self.assertTrue(models.render("origin",t,"Q").endswith("Q\nANSWER:"))
        messages,opts=models.render("control",t,"Q")
        self.assertTrue(opts["enable_thinking"])
        self.assertEqual(messages,[{"role":"user","content":models.prompt("Q")}])
        self.assertNotIn("enable_thinking",models.render("reasoner",t,"Q")[1])

    def test_checkpoints(self):
        self.assertEqual(models.PINS["control"], ("Qwen/Qwen3-8B",
                         "b968826d9c46dd6066d109eabc6255188de91218"))
        for name in ("model-00005-of-00005.safetensors","model-00001-of-000002.safetensors"):
            self.assertTrue(models.wanted(name))
        for name in ("../config.json","model.bin","weights.py"):
            self.assertFalse(models.wanted(name))

    def test_snapshot_integrity(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            folder=root/"control"
            folder.mkdir()
            files={}
            for name in models.REQUIRED | {"model.safetensors"}:
                (folder/name).write_bytes(b"fixture")
                files[name]=digest(b"fixture")
            repo,rev=models.PINS["control"]
            lock=folder/"ockham-lock.json"
            lock.write_text(encode(dict(repo=repo,revision=rev,files=files)))
            self.assertEqual(len(models.verify_model(root,"control")),64)
            (folder/"config.json").write_bytes(b"drift")
            with self.assertRaisesRegex(ValueError,"changed"):
                models.verify_model(root,"control")
            lock.write_text(encode(dict(repo=repo,revision="main",files=files)))
            with self.assertRaisesRegex(ValueError,"Wrong checkpoint"):
                models.verify_model(root,"control")


class Pipeline(unittest.TestCase):
    def setUp(self):
        stack=ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(redirect_stdout(StringIO()))
        self.root=Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(a,"LocalModel",Stub))
        stack.enter_context(patch.object(a,"verify_model",return_value="f"*64))
        stack.enter_context(patch.object(a,"version",return_value="test"))
        stack.enter_context(patch.object(a,"git_head",return_value="a"*40))

    def record(self,role="control",count=4,resume=False):
        return a.run(self.root/role,self.root,role,count,resume)

    def test_three_complete_runs(self):
        paths=[]
        for role in models.PINS:
            result=self.record(role,1000)
            self.assertEqual(result["complete_pairs"],150)
            self.assertEqual(result["totals"]["answered"],1000)
            paths.append(self.root/role)
        report=a.compare(paths)
        self.assertEqual(report["eligible"],["origin","reasoner"])
        self.assertEqual(report["scores"]["control"]["invalid_accepted"],0)
        with self.assertRaises(ValueError):
            a.compare([paths[0]]*3)

    def test_resume(self):
        with patch.object(Stub,"answer",side_effect=[observation("2"),KeyboardInterrupt]):
            with self.assertRaises(KeyboardInterrupt):
                self.record()
        path=self.root/"control"
        first=(path/"case-0000.json").read_bytes()
        with self.assertRaisesRegex(ValueError,"settings"):
            self.record(count=5,resume=True)
        self.record(resume=True)
        self.assertEqual(first,(path/"case-0000.json").read_bytes())
        self.assertEqual(a.verify(path)[1]["scope"],"smoke")
        with self.assertRaisesRegex(ValueError,"sealed"):
            self.record(resume=True)
        with self.assertRaises(ValueError):
            a.compare([path]*3)

    def test_tamper_and_gaps(self):
        self.record()
        path=self.root/"control"
        last=path/"case-0003.json"
        row=json.loads(last.read_bytes())
        row["raw"]="ANSWER: 1"
        last.write_text(encode(row))
        with self.assertRaisesRegex(ValueError,"Receipt"):
            a.verify(path)
        (path/"case-0001.json").unlink()
        with self.assertRaisesRegex(ValueError,"Missing"):
            a.verify(path)

    def test_different_profile(self):
        self.record()
        with patch.object(a,"BUDGET",32):
            with self.assertRaisesRegex(ValueError,"profile"):
                a.verify(self.root/"control")

    def test_limits(self):
        for n in (-1,0,1001):
            with self.assertRaises(ValueError):
                self.record(count=n)
