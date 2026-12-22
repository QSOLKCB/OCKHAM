"""Boundary tests with tiny Hub and tensor stand-ins. No network or GPU required."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from ockham import audition, models


class Loader(unittest.TestCase):
    def test_pinned_provision(self):
        hub = MagicMock()
        repo, revision = models.PINS["reasoner"]
        shard = "model-00001-of-000002.safetensors"
        data = {name: b"{}" for name in models.REQUIRED}
        data[shard] = b"sample"
        data["model.safetensors.index.json"] = json.dumps(
            {"weight_map": {"layer": shard}}).encode()
        siblings = []
        for name, raw in data.items():
            lfs = SimpleNamespace(sha256=sha256(raw).hexdigest()) if name == shard else None
            blob = sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
            siblings.append(SimpleNamespace(rfilename=name, lfs=lfs, blob_id=blob))
        info = SimpleNamespace(sha=revision, siblings=siblings)
        hub.HfApi.return_value.model_info.return_value = info

        def download(model, name, **kwargs):
            self.assertEqual((model, kwargs["revision"]), (repo, revision))
            path = kwargs["local_dir"] / name
            path.write_bytes(data[name])
            return str(path)

        hub.hf_hub_download.side_effect = download
        with tempfile.TemporaryDirectory() as tmp, patch.dict("sys.modules", huggingface_hub=hub):
            root = Path(tmp)
            (root/"reasoner").mkdir()
            models.provision(root, "reasoner")
            models.verify_model(root, "reasoner")
            data[shard] = b"corrupted"
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                models.provision(root, "reasoner")
            info.sha = "moving-revision"
            with self.assertRaisesRegex(ValueError, "different revision"):
                models.provision(root, "reasoner")

    def test_budget_boundary_scoring(self):
        case = dict(id="boundary", category="general", family="arithmetic", pair=None, answer=123)
        local = models.LocalModel.__new__(models.LocalModel)
        local.tokenizer = MagicMock(eos_token_id=99)
        local.tokenizer.apply_chat_template.return_value = "formatted prompt"
        local.tokenizer.return_value.input_ids.to.return_value.shape = (1, 21)
        local.model = MagicMock()
        local.torch = MagicMock()
        local.torch.cuda.max_memory_allocated.return_value = 256
        generated = local.model.generate.return_value.__getitem__.return_value.tolist
        for role, budget, last, raw, capped in [
            ("origin", 3, 10, "123\n", False),
            ("origin", audition.BUDGET, 10, "123\n", False),
            ("origin", 3, 99, "123", False),
            ("origin", 3, 3, "123", True),
            ("control", 3, 10, "123\n", True),
            ("reasoner", 3, 10, "123\n", True),
        ]:
            with self.subTest(role=role, budget=budget, last=last):
                local.role = role
                generated.return_value = [1] * (budget - 3) + [1, 2, last]
                local.tokenizer.decode.return_value = raw
                response = local.answer("Q", budget)
                self.assertIs(response["capped"], capped)
                totals = audition.score([case], [dict(response, id=case["id"], elapsed_ms=1)])["totals"]
                self.assertEqual(totals["correct"], int(not capped))

    def test_generate_completion(self):
        torch = MagicMock()
        transformers = MagicMock()
        tok = transformers.AutoTokenizer.from_pretrained.return_value
        tok.eos_token_id = 99
        tok.return_value.input_ids.to.return_value.shape = (1, 21)
        tok.decode.return_value = " 123\n"
        model = transformers.AutoModelForCausalLM.from_pretrained.return_value.eval.return_value
        model.generate.return_value.__getitem__.return_value.tolist.return_value = [1, 2, 99]
        torch.cuda.max_memory_allocated.return_value = 256
        with patch.dict("sys.modules", torch=torch, transformers=transformers), patch.dict("os.environ"):
            for role in models.PINS:
                local = models.LocalModel(Path("local")/role, role)
                tok.apply_chat_template.return_value = "formatted prompt"
                response = local.answer("Q", 3)
                self.assertEqual(response["raw"], " 123\n")
                self.assertFalse(response["capped"])
                kwargs = model.generate.call_args.kwargs
                self.assertFalse(kwargs["do_sample"])
                self.assertEqual(kwargs["max_new_tokens"], 3)
                self.assertEqual(kwargs["stop_strings"], ["\n"] if role == "origin" else None)
                for loader in (transformers.AutoTokenizer, transformers.AutoModelForCausalLM):
                    options = loader.from_pretrained.call_args.kwargs
                    self.assertTrue(options["local_files_only"])
                    self.assertFalse(options["trust_remote_code"])
            torch.cuda.is_available.return_value = False
            with self.assertRaisesRegex(RuntimeError, "CUDA"):
                models.LocalModel(Path("local"), "control")
