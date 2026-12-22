"""Task expertise (Appendix A2) and the change in expertise, Equation (6).

Step 1, score: each O*NET 27.2 task with its occupation title is put into the printed prompt
(Appendix A2, PDF pages 57 and 58; its text is not in this file, --prompt names the file that holds it) and a model returns
a JSON object with an expertise score from 0 to 100. The paper used GPT-4o; snapshot, temperature and
number of calls per task are not printed. Backends:
  stub (default): a made-up score from a hash of the task text, FOR EXECUTION ONLY; its numbers mean nothing
  openai: calls the OpenAI chat API (needs OPENAI_API_KEY, paid). Never called by the census project.
  file:   reads scores already made, --scores <csv with task_id, expertise>
Step 2, aggregate: occupation mean expertise with O*NET IM weights (as Equation (5)), all tasks and
unexposed tasks only (beta == 0, PDF p. 17, Equation (6)); Delta Expertise = unexposed mean - all mean.
Occupations with no unexposed task get no value (choice; Table 1 prints 781 values against 889).
--weights, --unrated, --labels and --level mean the same as in 01_exposure.py: give both scripts the same ones.
Tasks with no score are counted on screen; a task scored twice stops the script.

Output: out/task_expertise_<backend>.csv and out/occ_expertise_<backend>.csv.
Under the stub backend the outputs go to test/ instead of out/, with the MADE UP header line."""
import argparse
import hashlib
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, ROOT, task_table, weighted_mean  # noqa: E402

PROMPT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "expertise_prompt.txt")
MADE_UP = "MADE UP, FOR EXECUTION ONLY"


def read_prompt(path=PROMPT_FILE):
    s = open(path, encoding="utf-8").read()
    if s.startswith("PASTE HERE") or "[OCCUPATION TITLE]" not in s or "[TASK DESCRIPTION]" not in s:
        raise SystemExit(f"{path}: paste the prompt of the paper's Appendix A2 (PDF pages 57 and 58) first")
    return s


def fill_prompt(prompt, title, task):
    return prompt.replace("[OCCUPATION TITLE]", title).replace("[TASK DESCRIPTION]", task)


def parse_reply(text):
    """The printed key is expertise_score; the form with a space is accepted too."""
    s = text[text.find("{"): text.rfind("}") + 1]
    obj = json.loads(s)
    for k in ("expertise_score", "expertise score"):
        if k in obj:
            v = float(obj[k])
            if not 0 <= v <= 100:
                raise ValueError(f"score out of range: {v}")
            return v
    raise KeyError("no expertise score in reply")


def score_stub(title, task):
    h = int(hashlib.sha256((title + "|" + task).encode()).hexdigest()[:8], 16)
    return parse_reply(json.dumps({"expertise_score": h % 101, "barrier_to_entry": "stub"}))


def score_openai(prompt, title, task, model="gpt-4o", temperature=0.0):  # pragma: no cover (paid, not run)
    from openai import OpenAI  # not installed here; install only with the project lead's ruling
    client = OpenAI()
    r = client.chat.completions.create(model=model, temperature=temperature,
                                       messages=[{"role": "user", "content": fill_prompt(prompt, title, task)}])
    return parse_reply(r.choices[0].message.content)


def occupation_expertise(t):
    allm = weighted_mean(t, "expertise").rename("expertise_all")
    unexp = weighted_mean(t[t["beta"] == 0], "expertise").rename("expertise_unexposed")
    o = pd.concat([allm, unexp], axis=1)
    o["delta_expertise"] = o["expertise_unexposed"] - o["expertise_all"]
    return o.reset_index()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", default="stub", choices=["stub", "openai", "file"])
    p.add_argument("--scores", help="csv with task_id, expertise (backend file)")
    p.add_argument("--limit", type=int, default=None, help="score only the first N tasks (testing)")
    p.add_argument("--prompt", default=PROMPT_FILE, help="file with the text of the paper's prompt (backend openai)")
    p.add_argument("--weights", default="IM", choices=["IM", "equal"])
    p.add_argument("--unrated", default="drop", choices=["drop", "equal"])
    p.add_argument("--labels", default="gpt4", choices=["gpt4", "human"])
    p.add_argument("--level", default="8", choices=["8", "6"])
    a = p.parse_args()
    t = task_table(a.weights, a.unrated, a.labels, a.level)
    if a.limit:
        t = t.head(a.limit)
    if a.backend == "stub":
        t["expertise"] = [score_stub(ti, ta) for ti, ta in zip(t["title"], t["task"])]
    elif a.backend == "openai":
        prompt = read_prompt(a.prompt)
        t["expertise"] = [score_openai(prompt, ti, ta) for ti, ta in zip(t["title"], t["task"])]
    else:
        s = pd.read_csv(a.scores)
        if s["task_id"].duplicated().any():
            raise SystemExit("scores file: a task_id appears twice")
        t = t.merge(s[["task_id", "expertise"]], on="task_id", how="left")
        print(f"tasks with no score, left out of the means: {t['expertise'].isna().sum()} of {len(t)}; "
              f"scores for unknown tasks, not used: {(~s['task_id'].isin(t['task_id'])).sum()}")
    o = occupation_expertise(t)
    dest = os.path.join(ROOT, "test") if a.backend == "stub" else OUT
    os.makedirs(dest, exist_ok=True)
    for name, df in ((f"task_expertise_{a.backend}.csv", t[["onet", "task_id", "beta", "w", "expertise"]]),
                     (f"occ_expertise_{a.backend}.csv", o)):
        path = os.path.join(dest, name)
        with open(path, "w") as f:
            if a.backend == "stub":
                f.write(MADE_UP + "\n")
            df.to_csv(f, index=False)
    print(f"wrote {len(t)} tasks, {o['delta_expertise'].notna().sum()} occupations with a change, to {dest}")


if __name__ == "__main__":
    main()
