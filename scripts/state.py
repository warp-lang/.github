#!/usr/bin/env python3
r"""Write profile/STATE.md from the repositories, and invent nothing.

What it reads:

- **The milestones**, from the roadmap in the `warp` checkout named by `--warp`.
  The number and repository come from the tables under `roadmap.md` §3.1 and
  §3.2; the name comes from the `#### Milestone <n> — <name>` block in §3.3;
  the status is every statement the roadmap makes about it, which is a
  `**Status:**` field naming a `word` in its §3.3 block and the one-word heading
  of the §3.x table it sits under ("Done" says `done`). Every statement must
  agree. A milestone with no status, two different statuses, or a table row
  repeated with different fields fails the run with the lines named: a table of
  guesses is worse than no table. A row repeated with the same fields is one
  milestone, and the run says which lines repeated.
- **Each repository's CI**, from the GitHub API: the newest workflow run on
  the repository's default branch. A call that fails after retries is printed
  as unavailable in that repository's row, never dropped.
- **The organization's stars**, summed from the listing the page is built
  from: each public repository's `stargazers_count`, written as a shields.io
  endpoint document (`--badges`) so the profile can show one number. A listing
  that carries no whole count for a repository fails the run rather than
  counting it as zero.
- **The corpus**, counted through the same helpers `warp`'s own CI uses
  (`tools/check_corpus_shape.py`, imported from the checkout), so the number
  printed here is the number that check reports: one case per directory.
- **The pinned specification**, from each repository's `SPEC.lock`.

The page's date is the date its facts were read. It only moves when something
below it changed, because a page that rewrites its own date every day opens a
pull request every day for no reason.
"""

import argparse
import base64
import contextlib
import datetime
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)

SECTION_HEADING = re.compile(r"^### (3\.\d+) +(\S.*?)\s*$")
MILESTONE_HEADING = re.compile(r"^#### Milestone (\d+)\s+[—–-]\s+(\S.*?)\s*$")
ANY_HEADING = re.compile(r"^#{1,6} ")
FIELD = re.compile(r"\*\*(Status|Repositor(?:y|ies)):\*\*")
TICKED = re.compile(r"`([^`]+)`")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
DATE_SENTENCE = re.compile(r"^Facts as of [^\n]*$", re.M)


class Problem(Exception):
    """The page cannot be produced from what is on disk."""


class ApiError(Exception):
    def __init__(self, reason, status=None):
        Exception.__init__(self, reason)
        self.reason = reason
        self.status = status


def fail(message):
    sys.exit("state: " + message)


def load_tool(warp, name):
    """Import warp's own tool of that name, so no helper is written twice."""
    path = os.path.join(warp, "tools", name + ".py")
    spec = importlib.util.spec_from_file_location("warp_" + name, path)
    if spec is None or spec.loader is None:
        fail("state: %s is not a Python module" % path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@contextlib.contextmanager
def inside(directory):
    before = os.getcwd()
    os.chdir(directory)
    try:
        yield
    finally:
        os.chdir(before)


class Api:
    def __init__(self, base, token):
        self.base = base.rstrip("/")
        self.token = token

    def get(self, path):
        """Read one URL. Everything this page reads is public, so a token that
        cannot see a repository (a workflow token is scoped to its own) falls
        back to asking as anyone could, rather than reporting the row blind."""
        if self.token:
            try:
                return self.fetch(path, self.token)
            except ApiError as error:
                if error.status not in (403, 404):
                    raise
        return self.fetch(path, None)

    def fetch(self, path, token):
        url = self.base + "/" + path.lstrip("/")
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "warp-state",
        }
        if token:
            headers["Authorization"] = "Bearer " + token
        reason = "no attempt"
        for attempt in range(3):
            request = urllib.request.Request(url, headers=headers)
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as error:
                reason = "HTTP %d" % error.code
                if error.code == 404:
                    raise ApiError(reason, 404)
                if error.code != 429 and error.code < 500:
                    raise ApiError(reason, error.code)
            except Exception as error:  # network, timeout, TLS, DNS, bad JSON
                reason = type(error).__name__
            time.sleep(2 * (attempt + 1))
        raise ApiError(reason)


def parse_roadmap(text):
    """Return {number: {"name", "repositories", "status"}} or raise Problem."""
    table = {}       # number -> (repositories, summary, line)
    named = {}       # number -> (name, line)
    declared = {}    # number -> (repositories, line), from the §3.3 field
    claims = {}      # number -> [(status word, where it is stated)]
    problems = []

    def claim(number, word, where):
        claims.setdefault(number, []).append((word, where))

    section_status = None
    section_heading = None
    in_tables = False
    current = None

    for line_number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()

        section = SECTION_HEADING.match(line)
        if section:
            in_tables = True
            current = None
            title = section.group(2)
            words = title.split()
            section_status = title.lower() if len(words) == 1 and words[0].isalpha() else None
            section_heading = (section.group(1) + " " + title, line_number)
            continue

        block = MILESTONE_HEADING.match(line)
        if block:
            current = int(block.group(1))
            name = block.group(2)
            if current in named and named[current][0] != name:
                problems.append(
                    "line %d: milestone %d is named %r here and %r at line %d"
                    % (line_number, current, name, named[current][0], named[current][1])
                )
            named.setdefault(current, (name, line_number))
            continue

        if ANY_HEADING.match(line):
            in_tables = False
            section_status = None
            current = None
            continue

        if in_tables and line.startswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if not cells:
                continue
            if not cells[0].isdigit():
                if cells[0] in ("Milestone", "") or set(cells[0]) <= set("-:"):
                    continue
                problems.append(
                    "line %d: %r is a row under §%s that does not start with a "
                    "milestone number, so the milestone it describes would vanish "
                    "from the page" % (line_number, cells[0], section_heading[0])
                )
                continue
            number = int(cells[0])
            repositories = TICKED.findall(cells[1]) if len(cells) > 1 else []
            summary = cells[2] if len(cells) > 2 else ""
            if number in table:
                if table[number][:2] != (repositories, summary):
                    problems.append(
                        "lines %d and %d: milestone %d is listed twice with different fields"
                        % (table[number][2], line_number, number)
                    )
                else:
                    print(
                        "state: line %d repeats milestone %d from line %d with the "
                        "same fields; counted once"
                        % (line_number, number, table[number][2]),
                        file=sys.stderr,
                    )
            else:
                table[number] = (repositories, summary, line_number)
            if section_status:
                claim(
                    number,
                    section_status,
                    "line %d, under the `%s` heading (line %d)"
                    % (line_number, section_heading[0], section_heading[1]),
                )
            continue

        if current is not None:
            marks = list(FIELD.finditer(line))
            for position, mark in enumerate(marks):
                end = marks[position + 1].start() if position + 1 < len(marks) else len(line)
                key = mark.group(1)
                ticked = TICKED.findall(line[mark.end():end])
                if key == "Status":
                    if ticked:
                        claim(current, ticked[0], "line %d, its Status field" % line_number)
                    else:
                        problems.append(
                            "line %d: milestone %d has a Status field that names no "
                            "backticked status" % (line_number, current)
                        )
                elif ticked:
                    declared[current] = (ticked, line_number)

    if not table:
        problems.append(
            "no milestone rows were found: §3.1 and §3.2 of the roadmap list "
            "the milestones as `| <number> | <repository> | ...`"
        )

    milestones = {}
    for number in sorted(set(table) | set(named)):
        stated = claims.get(number, [])
        words = sorted({word for word, _ in stated})
        if not stated:
            problems.append("milestone %d: nothing in the roadmap states its status" % number)
        elif len(words) > 1:
            problems.append(
                "milestone %d: its status is stated as %s"
                % (number, " and ".join("%r at %s" % entry for entry in stated))
            )
        if number in named and number not in table:
            problems.append(
                "line %d: milestone %d is defined there, but no §3.1 or §3.2 row "
                "gives its repository" % (named[number][1], number)
            )
        if number in table:
            repositories = table[number][0]
            if number in declared and sorted(declared[number][0]) != sorted(repositories):
                problems.append(
                    "milestone %d: line %d lists %s and line %d lists %s"
                    % (
                        number,
                        table[number][2],
                        ", ".join(repositories) or "no repository",
                        declared[number][1],
                        ", ".join(declared[number][0]),
                    )
                )
            milestones[number] = {
                "name": named.get(number, (None,))[0],
                "repositories": repositories,
                "status": words[0] if words else None,
            }

    if problems:
        raise Problem(problems)
    return milestones


def plain_date(moment):
    return "%d %s %d" % (moment.day, MONTHS[moment.month - 1], moment.year)


def plain_moment(text):
    try:
        moment = datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return text or "an unstated time"
    return "%s at %02d:%02d UTC" % (plain_date(moment), moment.hour, moment.minute)


def public_repositories(api, org):
    """Every public repository in the organization, and how many were withheld.

    The organization states how many public repositories it has, so a list that
    comes back short — because a workflow token sees one repository, or because
    there are more than a page of them — is an error rather than a shorter page.
    """
    try:
        listed = api.get("orgs/%s/repos?per_page=100" % org)
        organization = api.get("orgs/%s" % org)
    except ApiError as error:
        fail("could not list %s's repositories: %s" % (org, error.reason))
    public = sorted(
        (repo for repo in listed if not repo.get("private")),
        key=lambda repo: repo["name"].lower(),
    )
    expected = organization.get("public_repos")
    if isinstance(expected, int) and len(public) != expected:
        fail(
            "the API returned %d public repositories and %s reports %d: a page "
            "that names every repository cannot be written from a partial list"
            % (len(public), org, expected)
        )
    withheld = len(listed) - len(public)
    return public, withheld


def starred(repositories):
    """Each public repository's star count, and the total over all of them.

    The count is read from the listing the page is built from, so the badge can
    never describe a different set of repositories than the page lists, and a
    repository added or removed from the organization moves both together. A
    repository whose count is missing, or is not a whole number, fails the run:
    a badge is a claim about how many people starred the organization, and a
    zero written in place of an unread number is a wrong claim on a public page.
    """
    counts = []
    broken = []
    for repo in repositories:
        count = repo.get("stargazers_count")
        if isinstance(count, bool) or not isinstance(count, int):
            broken.append(repo["name"])
        else:
            counts.append((repo["name"], count))
    if broken:
        fail(
            "the repository listing carries no whole star count for %s, so no "
            "badge was written: a count of zero in place of an unread number "
            "would be a wrong number on the organization page" % conjunction(broken)
        )
    return counts, sum(count for _, count in counts)


def badge_document(total):
    """Shields' endpoint schema, and nothing a reader of it could trip on.

    Shields reads three fields from an endpoint document: a schema version it
    knows, a label, and a message it draws as the badge's value. `message` is a
    string because that is what shields renders, and the document holds no
    date, so its content changes exactly when the number does.
    """
    return (
        json.dumps(
            {"schemaVersion": 1, "label": "stars", "message": str(total)},
            indent=2,
        )
        + "\n"
    )


def write_badge(path, total):
    """Write the endpoint document, and only when the number in it changed.

    A badge rewritten on a day nothing changed would open the same pull request
    every day, which is the reason the page keeps its own date still.
    """
    text = badge_document(total)
    previous = None
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as handle:
                previous = handle.read()
        except OSError as error:
            fail("cannot read %s: %s" % (path, error))
    if previous == text:
        print("state: unchanged (%s reads %d stars)" % (path, total), file=sys.stderr)
        return
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    print("state: written (%s reads %d stars)" % (path, total), file=sys.stderr)


def latest_run(api, org, repo):
    query = urllib.parse.urlencode({"branch": repo["default_branch"], "per_page": 1})
    try:
        data = api.get("repos/%s/%s/actions/runs?%s" % (org, repo["name"], query))
    except ApiError as error:
        return {"unavailable": error.reason}
    runs = data.get("workflow_runs") or []
    if not runs:
        return {"none": True}
    run = runs[0]
    return {
        "name": run.get("name") or "workflow",
        "number": run.get("run_number"),
        "conclusion": run.get("conclusion") or run.get("status") or "unknown",
        "url": run.get("html_url"),
        "started": run.get("created_at"),
    }


def pinned(api, org, repo):
    """The commit this repository's SPEC.lock pins, or None when it has none."""
    try:
        data = api.get("repos/%s/%s/contents/SPEC.lock" % (org, repo["name"]))
    except ApiError as error:
        if error.status == 404:
            return None
        raise
    try:
        text = base64.b64decode(data.get("content") or "").decode("utf-8").strip()
    except (ValueError, UnicodeDecodeError) as error:
        raise Problem(["%s/SPEC.lock: cannot be decoded: %s" % (repo["name"], error)])
    if not COMMIT.match(text):
        raise Problem(
            [
                "%s/SPEC.lock: holds %r, not one commit hash on one line"
                % (repo["name"], text.splitlines()[0] if text else "")
            ]
        )
    return text


def repository_list(milestone):
    return ", ".join("`%s`" % name for name in milestone["repositories"]) or "—"


def conjunction(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(str(item) for item in items)
    return ", ".join(str(item) for item in items[:-1]) + " and " + str(items[-1])


def milestones_section(org, milestones):
    roadmap = "https://github.com/%s/warp/blob/main/docs/roadmap.md" % org
    lines = [
        "## Milestones",
        "",
        "Every milestone in [the roadmap](%s) §3, with the status that page gives it."
        % roadmap,
        "",
        "| # | Milestone | Repository | Status |",
        "| --- | --- | --- | --- |",
    ]
    for number in sorted(milestones):
        milestone = milestones[number]
        lines.append(
            "| %d | %s | %s | `%s` |"
            % (
                number,
                milestone["name"] or "—",
                repository_list(milestone),
                milestone["status"],
            )
        )
    lines.append("")
    unnamed = [number for number in sorted(milestones) if not milestones[number]["name"]]
    if unnamed:
        lines.append(
            "The roadmap gives milestones %s no name; it records them by what they "
            "delivered, in its §3.1 table." % conjunction(unnamed)
        )
        lines.append("")
    return lines


def ci_section(org, rows):
    lines = [
        "## Continuous integration",
        "",
        "Every public repository in the organization, and the newest workflow run "
        "on its default branch.",
        "",
        "| Repository | Latest run | Conclusion | Started |",
        "| --- | --- | --- | --- |",
    ]
    failed = []
    for repo, run in rows:
        link = "[`%s`](https://github.com/%s/%s)" % (repo["name"], org, repo["name"])
        if "unavailable" in run:
            failed.append(repo["name"])
            lines.append("| %s | unavailable: %s | — | — |" % (link, run["unavailable"]))
        elif run.get("none"):
            lines.append(
                "| %s | no workflow run on `%s` | — | — |"
                % (link, repo["default_branch"])
            )
        else:
            conclusion = str(run["conclusion"]).replace("_", " ")
            lines.append(
                "| %s | [%s #%s](%s) | %s | %s |"
                % (
                    link,
                    run["name"],
                    run["number"],
                    run["url"],
                    "**%s**" % conclusion if conclusion != "success" else conclusion,
                    plain_moment(run["started"]),
                )
            )
    lines.append("")
    if failed:
        lines.append(
            "`unavailable` is a call to the GitHub API that failed for %s: the "
            "repository's state is unknown here, not green." % conjunction(failed)
        )
        lines.append("")
    return lines


def corpus_section(org, warp_commit, counts, pins):
    warp = "https://github.com/%s/warp" % org
    tree = warp + "/tree/main/"
    lines = [
        "## The corpus",
        "",
        "The cases the compilers are judged against, in [`warp`](%s) at [`%s`]"
        "(%s/commit/%s). A case is a directory, counted the way [`warp`'s corpus "
        "check](%s/blob/main/tools/check_corpus_shape.py) counts it."
        % (warp, warp_commit[:7], warp, warp_commit, warp),
        "",
        "| Where | Cases |",
        "| --- | --- |",
        "| [`examples/`](%sexamples) — programs the compiler must accept | %d |"
        % (tree, counts["examples"]),
        "| [`tests/`](%stests) — programs it must reject, with the diagnostics "
        "expected | %d |" % (tree, counts["tests"]),
        "",
    ]
    if pins:
        lines += [
            "Each compiler names the `warp` commit it was built against in its "
            "`SPEC.lock`, which is the only place that pin is written:",
            "",
            "| Repository | Pins `warp` at |",
            "| --- | --- |",
        ]
        for repo_name, sha in pins:
            lines.append(
                "| [`%s`](https://github.com/%s/%s) | [`%s`](%s/commit/%s) |"
                % (repo_name, org, repo_name, sha[:7], warp, sha)
            )
        lines.append("")
    else:
        lines += [
            "No repository in the organization has a `SPEC.lock`, so nothing names "
            "a `warp` commit it was built against.",
            "",
        ]
    return lines


def page(org, date, body):
    workflow = "https://github.com/%s/.github/actions/workflows/state.yml" % org
    head = (
        "<!-- Generated by %s from the repositories. Edit scripts/state.py, "
        "not this file. -->\n\n# State of Warp\n\n"
        % workflow
    )
    head += (
        "Facts as of %s, read from the repositories rather than written by hand. "
        "The [State workflow](%s) rewrites this page only when one of these facts "
        "changes, so a date that has not moved means nothing has changed; the "
        "workflow's own runs say when it last ran.\n\n" % (date, workflow)
    )
    return head + "\n".join(body) + "\n"


def without_date(text):
    return DATE_SENTENCE.sub("Facts as of <date>", text)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--org", default="warp-lang")
    parser.add_argument("--warp", required=True, help="a checkout of the warp repository")
    parser.add_argument("--out", default="profile/STATE.md")
    parser.add_argument(
        "--badges",
        default="profile/badges/stars.json",
        help="where the shields.io endpoint document for the total stars is written",
    )
    parser.add_argument(
        "--api", default=os.environ.get("GITHUB_API_URL", "https://api.github.com")
    )
    args = parser.parse_args(argv)

    api = Api(args.api, os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))
    # Importing warp's tools must not leave __pycache__ in someone's checkout.
    sys.dont_write_bytecode = True
    links = load_tool(args.warp, "check_docs_links")
    shape = load_tool(args.warp, "check_corpus_shape")

    roadmap_path = os.path.join(args.warp, "docs", "roadmap.md")
    try:
        roadmap = links.read_text(roadmap_path)
    except OSError as error:
        fail("cannot read %s: %s" % (roadmap_path, error))
    try:
        milestones = parse_roadmap(roadmap)
    except Problem as problem:
        print("state: the roadmap cannot be parsed, so no page was written:", file=sys.stderr)
        for line in problem.args[0]:
            print("  " + line, file=sys.stderr)
        return 1

    with inside(args.warp):
        tracked = shape.tracked_files()
    counts = {root: len(shape.cases(tracked, root)) for root in ("examples", "tests")}
    try:
        warp_commit = subprocess.run(
            ["git", "-C", args.warp, "rev-parse", "HEAD"],
            capture_output=True,
            check=True,
        ).stdout.decode().strip()
    except (subprocess.CalledProcessError, OSError) as error:
        fail("cannot read the commit of %s: %s" % (args.warp, error))

    repositories, withheld = public_repositories(api, args.org)
    stars, total = starred(repositories)

    rows = []
    pins = []
    unreadable = []
    for repo in repositories:
        rows.append((repo, latest_run(api, args.org, repo)))
        try:
            sha = pinned(api, args.org, repo)
        except ApiError as error:
            unreadable.append("%s (%s)" % (repo["name"], error.reason))
            continue
        except Problem as problem:
            print("state: %s" % problem.args[0][0], file=sys.stderr)
            return 1
        if sha:
            pins.append((repo["name"], sha))
    if unreadable:
        print(
            "state: SPEC.lock unreadable in %s" % ", ".join(unreadable), file=sys.stderr
        )

    body = []
    body += milestones_section(args.org, milestones)
    body += ci_section(args.org, rows)
    body += corpus_section(args.org, warp_commit, counts, pins)
    if withheld:
        body.append(
            "%d private repositories are not shown: this page is public."
            % withheld
        )
        body.append("")

    text = page(args.org, plain_date(datetime.datetime.now(datetime.timezone.utc)), body)

    previous = ""
    if os.path.exists(args.out):
        try:
            previous = links.read_text(args.out)
        except OSError as error:
            fail("cannot read %s: %s" % (args.out, error))
    if without_date(previous) == without_date(text):
        print("state: unchanged (%s is current)" % args.out, file=sys.stderr)
    else:
        directory = os.path.dirname(os.path.abspath(args.out))
        os.makedirs(directory, exist_ok=True)
        with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        print("state: written (%s)" % args.out, file=sys.stderr)

    write_badge(args.badges, total)

    print(
        "state: %d milestones, %d repositories, %d examples, %d tests, %d pins, "
        "%d unavailable, %d stars (%s)"
        % (
            len(milestones),
            len(repositories),
            counts["examples"],
            counts["tests"],
            len(pins),
            sum(1 for _, run in rows if "unavailable" in run),
            total,
            ", ".join("%s %d" % (name, count) for name, count in stars),
        ),
        file=sys.stderr,
    )
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
