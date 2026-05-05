"""
Git Commit Forensics Analyzer
Detects fake/manipulated git commit histories.
"""

import subprocess
import os
import re
import math
import statistics
from datetime import datetime, timezone
from collections import Counter, defaultdict


class CommitData:
    """Represents a single parsed git commit."""
    def __init__(self, hash, author_name, author_email, author_date, committer_name,
                 committer_email, committer_date, subject, gpg_status, files_changed,
                 insertions, deletions):
        self.hash = hash
        self.author_name = author_name
        self.author_email = author_email
        self.author_date = author_date  # datetime
        self.committer_name = committer_name
        self.committer_email = committer_email
        self.committer_date = committer_date  # datetime
        self.subject = subject
        self.gpg_status = gpg_status
        self.files_changed = files_changed
        self.insertions = insertions
        self.deletions = deletions
        self.score = 0
        self.flags = []

    def ad_cd_diff_seconds(self):
        return abs((self.committer_date - self.author_date).total_seconds())

    def to_dict(self):
        return {
            "hash": self.hash,
            "short_hash": self.hash[:7],
            "author_name": self.author_name,
            "author_email": self.author_email,
            "author_date": self.author_date.isoformat(),
            "committer_name": self.committer_name,
            "committer_email": self.committer_email,
            "committer_date": self.committer_date.isoformat(),
            "subject": self.subject,
            "gpg_status": self.gpg_status,
            "files_changed": self.files_changed,
            "insertions": self.insertions,
            "deletions": self.deletions,
            "ad_cd_diff_seconds": self.ad_cd_diff_seconds(),
            "score": self.score,
            "flags": self.flags,
        }


def _serialize(obj):
    """Convert Counter/defaultdict to plain dicts for JSON."""
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_serialize(v) for v in obj]
    return obj


def run_git(repo_path, args):
    """Run a git command and return stdout."""
    cmd = ["git", "-C", repo_path] + args
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return result.stdout.strip()
    except Exception as e:
        return ""


def parse_commits(repo_path):
    """Parse all commits from the repository."""
    # Step 1: Get commit metadata
    sep = "---COMMIT_SEP---"
    fmt = f"%H%n%an%n%ae%n%ai%n%cn%n%ce%n%ci%n%s%n%G?%n{sep}"
    raw = run_git(repo_path, ["log", "--reverse", f"--format={fmt}"])

    if not raw:
        return []

    # Step 2: Get per-commit stats separately
    stat_raw = run_git(repo_path, ["log", "--reverse", "--format=%H", "--shortstat"])
    stat_map = {}
    if stat_raw:
        current_hash = None
        for line in stat_raw.split("\n"):
            line = line.strip()
            if not line:
                continue
            if re.match(r'^[0-9a-f]{40}$', line):
                current_hash = line
            elif current_hash and 'changed' in line:
                files_changed = insertions = deletions = 0
                m = re.search(r'(\d+) files? changed', line)
                if m:
                    files_changed = int(m.group(1))
                m = re.search(r'(\d+) insertions?', line)
                if m:
                    insertions = int(m.group(1))
                m = re.search(r'(\d+) deletions?', line)
                if m:
                    deletions = int(m.group(1))
                stat_map[current_hash] = (files_changed, insertions, deletions)
                current_hash = None

    blocks = raw.split(sep)
    commits = []

    for block in blocks:
        block = block.strip()
        if not block:
            continue

        lines = block.split("\n")
        if len(lines) < 9:
            continue

        try:
            author_date = datetime.fromisoformat(lines[3])
            committer_date = datetime.fromisoformat(lines[6])
        except ValueError:
            continue

        commit_hash = lines[0]
        stats = stat_map.get(commit_hash, (0, 0, 0))

        commit = CommitData(
            hash=commit_hash,
            author_name=lines[1],
            author_email=lines[2],
            author_date=author_date,
            committer_name=lines[4],
            committer_email=lines[5],
            committer_date=committer_date,
            subject=lines[7],
            gpg_status=lines[8],
            files_changed=stats[0],
            insertions=stats[1],
            deletions=stats[2],
        )
        commits.append(commit)

    return commits


def analyze_timestamps(commits):
    """Layer 1: Timestamp analysis."""
    results = {
        "ad_cd_mismatches": [],
        "timezone_distribution": Counter(),
        "hour_distribution": Counter(),
        "weekday_distribution": Counter(),
        "interval_stats": {},
        "score": 0,
        "findings": [],
    }

    if not commits:
        return results

    # AD vs CD comparison
    for c in commits:
        diff = c.ad_cd_diff_seconds()
        tz_str = c.author_date.strftime("%z")
        results["timezone_distribution"][tz_str] += 1
        results["hour_distribution"][c.author_date.hour] += 1
        results["weekday_distribution"][c.author_date.weekday()] += 1

        if diff > 3600:  # > 1 hour
            results["ad_cd_mismatches"].append({
                "hash": c.hash[:7],
                "diff_hours": round(diff / 3600, 1),
                "author_date": c.author_date.isoformat(),
                "committer_date": c.committer_date.isoformat(),
            })
            c.score += 30
            c.flags.append(f"AD-CD fark: {round(diff/3600,1)} saat")

    # Check if ALL commits have same AD=CD (batch creation with same fake dates)
    all_same = all(c.ad_cd_diff_seconds() < 2 for c in commits)
    cd_dates = [c.committer_date.date() for c in commits]
    unique_cd_dates = set(cd_dates)

    if len(commits) > 3 and len(unique_cd_dates) == 1 and all_same:
        results["score"] += 40
        results["findings"].append("🔴 Tüm commit'lerin Committer Date'i aynı gün — toplu üretim")

    # Interval analysis
    if len(commits) > 2:
        intervals = []
        for i in range(1, len(commits)):
            diff = (commits[i].author_date - commits[i-1].author_date).total_seconds()
            intervals.append(diff)

        if intervals:
            mean_interval = statistics.mean(intervals)
            if len(intervals) > 1:
                stddev_interval = statistics.stdev(intervals)
                cv = stddev_interval / mean_interval if mean_interval > 0 else 0
            else:
                stddev_interval = 0
                cv = 0

            results["interval_stats"] = {
                "mean_days": round(mean_interval / 86400, 1),
                "stddev_days": round(stddev_interval / 86400, 1),
                "cv": round(cv, 2),
                "min_days": round(min(intervals) / 86400, 1),
                "max_days": round(max(intervals) / 86400, 1),
            }

            if cv < 0.3 and len(commits) > 4:
                results["score"] += 25
                results["findings"].append(f"🔴 Commit aralıkları çok düzenli (CV={round(cv,2)}) — algoritmik üretim")

    # Working hours check
    work_hours = sum(1 for c in commits if 9 <= c.author_date.hour <= 18)
    if len(commits) > 4 and work_hours == len(commits):
        results["score"] += 10
        results["findings"].append("🟡 Tüm commit'ler mesai saatlerinde (09-18)")

    # Weekend check
    weekend_commits = sum(1 for c in commits if c.author_date.weekday() >= 5)
    if len(commits) > 10 and weekend_commits == 0:
        results["findings"].append("🟡 Hiç hafta sonu commit'i yok")

    # AD-CD mismatch scoring
    if len(results["ad_cd_mismatches"]) > 0:
        pct = len(results["ad_cd_mismatches"]) / len(commits) * 100
        results["score"] += min(30, int(pct / 3))
        results["findings"].append(
            f"🔴 {len(results['ad_cd_mismatches'])}/{len(commits)} commit'te AD≠CD farkı (>1 saat)"
        )

    return results


def analyze_identity(commits):
    """Layer 2: Author identity verification."""
    results = {
        "unique_authors": [],
        "unique_emails": [],
        "gpg_summary": Counter(),
        "author_committer_mismatches": [],
        "score": 0,
        "findings": [],
    }

    if not commits:
        return results

    authors = set()
    emails = set()

    for c in commits:
        authors.add(c.author_name)
        emails.add(c.author_email)
        results["gpg_summary"][c.gpg_status] += 1

        if c.author_name != c.committer_name or c.author_email != c.committer_email:
            results["author_committer_mismatches"].append({
                "hash": c.hash[:7],
                "author": f"{c.author_name} <{c.author_email}>",
                "committer": f"{c.committer_name} <{c.committer_email}>",
            })

    results["unique_authors"] = list(authors)
    results["unique_emails"] = list(emails)

    # GPG scoring
    unsigned = results["gpg_summary"].get("N", 0)
    signed_good = results["gpg_summary"].get("G", 0)

    if unsigned == len(commits):
        results["score"] += 15
        results["findings"].append("🟡 Hiçbir commit GPG imzalı değil — doğrulama yapılamaz")

    if signed_good == len(commits):
        results["score"] -= 20
        results["findings"].append("🟢 Tüm commit'ler geçerli GPG imzasına sahip")

    return results


def analyze_content(commits):
    """Layer 3: Content and behavior analysis."""
    results = {
        "message_patterns": [],
        "diff_stats": [],
        "score": 0,
        "findings": [],
    }

    if not commits:
        return results

    # Message pattern analysis
    subjects = [c.subject for c in commits]

    # Check for template-like messages
    # Normalize: replace numbers/dates with placeholders
    normalized = [re.sub(r'\d{4}-\d{2}-\d{2}', 'DATE', s) for s in subjects]
    normalized = [re.sub(r'\d+', 'N', s) for s in normalized]
    pattern_counts = Counter(normalized)

    most_common = pattern_counts.most_common(5)
    results["message_patterns"] = [{"pattern": p, "count": c} for p, c in most_common]

    # If >50% messages match the same pattern
    if most_common and most_common[0][1] > len(commits) * 0.5 and len(commits) > 3:
        results["score"] += 15
        results["findings"].append(
            f"🟡 Commit mesajlarının %{int(most_common[0][1]/len(commits)*100)}'i aynı kalıpta"
        )

    # Check conventional commit prefixes
    prefix_pattern = re.compile(r'^(feat|fix|docs|chore|refactor|test|style|perf|ci|build|release):')
    prefixed = sum(1 for s in subjects if prefix_pattern.match(s))
    if prefixed == len(commits) and len(commits) > 3:
        results["findings"].append("ℹ️ Tüm commit'ler conventional commit formatında")

    # Diff size analysis
    sizes = [c.insertions + c.deletions for c in commits]
    if sizes and len(sizes) > 2:
        mean_size = statistics.mean(sizes)
        if len(sizes) > 1:
            stddev_size = statistics.stdev(sizes)
            cv = stddev_size / mean_size if mean_size > 0 else 0
        else:
            cv = 0

        results["diff_stats"] = {
            "mean_lines": round(mean_size, 1),
            "cv": round(cv, 2),
        }

        if cv < 0.2 and len(commits) > 4:
            results["score"] += 10
            results["findings"].append(
                f"🟡 Commit boyutları çok benzer (CV={round(cv,2)}) — otomatik üretim olabilir"
            )

    return results


def analyze_statistical(commits):
    """Layer 4: Statistical anomaly detection."""
    results = {
        "hour_histogram": {},
        "weekday_histogram": {},
        "heatmap": {},
        "score": 0,
        "findings": [],
    }

    if not commits:
        return results

    # Hour distribution
    hours = Counter()
    for c in commits:
        hours[c.author_date.hour] += 1
    results["hour_histogram"] = {str(h): hours.get(h, 0) for h in range(24)}

    # Weekday distribution
    day_names = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
    weekdays = Counter()
    for c in commits:
        weekdays[c.author_date.weekday()] += 1
    results["weekday_histogram"] = {day_names[d]: weekdays.get(d, 0) for d in range(7)}

    # Heatmap: weekday x hour
    heatmap = defaultdict(lambda: defaultdict(int))
    for c in commits:
        day = day_names[c.author_date.weekday()]
        hour = c.author_date.hour
        heatmap[day][hour] += 1
    results["heatmap"] = {d: dict(h) for d, h in heatmap.items()}

    # Chi-square-like uniformity test for hours
    if len(commits) > 10:
        expected = len(commits) / 24
        chi_sq = sum((hours.get(h, 0) - expected) ** 2 / expected for h in range(24))
        # Low chi-square = too uniform
        if chi_sq < 15:  # Very uniform
            results["score"] += 15
            results["findings"].append("🟡 Commit saat dağılımı olağandışı şekilde homojen")

    return results


def analyze_reflog(repo_path, commits):
    """Layer 5: Reflog and filesystem forensics."""
    results = {
        "reflog_entries": [],
        "bulk_creation_detected": False,
        "object_timestamps": [],
        "fs_vs_claimed": {},
        "score": 0,
        "findings": [],
    }

    # --- Method 1: Parse raw .git/logs/HEAD for real Unix timestamps ---
    logs_path = os.path.join(repo_path, ".git", "logs", "HEAD")
    if os.path.exists(logs_path):
        real_timestamps = []
        entries = []
        try:
            with open(logs_path, "r") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    # Format: old_hash new_hash author <email> unix_timestamp tz\taction
                    parts = line.split("\t", 1)
                    if len(parts) >= 2:
                        meta = parts[0]
                        action = parts[1]
                        # Extract unix timestamp from meta
                        m = re.search(r'(\d{10,})\s+[+-]\d{4}$', meta)
                        if m:
                            ts = int(m.group(1))
                            real_timestamps.append(ts)
                            dt = datetime.fromtimestamp(ts)
                            entries.append({
                                "ref": f"HEAD@{{{len(entries)}}}",
                                "action": action,
                                "date": dt.isoformat(),
                            })
        except Exception:
            pass

        results["reflog_entries"] = entries[:30]

        if len(real_timestamps) > 3:
            span = max(real_timestamps) - min(real_timestamps)
            claimed_span = 0
            if commits:
                claimed_span = abs((commits[-1].author_date - commits[0].author_date).total_seconds())

            # If all reflog entries are within a short window
            if span < 600:  # All within 10 minutes
                results["bulk_creation_detected"] = True
                results["score"] += 40
                results["findings"].append(
                    f"🔴 Reflog: Tüm {len(real_timestamps)} işlem {int(span)} saniye içinde — TOPLU ÜRETİM"
                )
            elif span < 3600:  # Within 1 hour
                results["bulk_creation_detected"] = True
                results["score"] += 30
                results["findings"].append(
                    f"🔴 Reflog: Tüm işlemler {int(span/60)} dakika içinde"
                )

            # Compare real span vs claimed span
            if claimed_span > 0 and span > 0:
                ratio = claimed_span / span
                if ratio > 100:  # Claimed 100x more time than actual
                    results["score"] += 35
                    results["findings"].append(
                        f"🔴 Reflog/Claimed oranı: Gerçek süre {int(span)}s, iddia edilen süre {int(claimed_span/86400)} gün — {int(ratio)}x fark"
                    )
                elif ratio > 10:
                    results["score"] += 20
                    results["findings"].append(
                        f"🟡 Reflog/Claimed oranı: {int(ratio)}x fark"
                    )
    else:
        # Fallback: use git reflog command  
        raw = run_git(repo_path, ["reflog", "--format=%gd|%gs|%ci"])
        if raw:
            entries = []
            for line in raw.split("\n"):
                parts = line.split("|")
                if len(parts) >= 3:
                    entries.append({"ref": parts[0], "action": parts[1], "date": parts[2]})
            results["reflog_entries"] = entries[:30]
        else:
            results["findings"].append("⚠️ Reflog verisi bulunamadı (remote clone veya süresi dolmuş)")

    # --- Method 2: .git/objects filesystem timestamps ---
    objects_path = os.path.join(repo_path, ".git", "objects")
    if os.path.exists(objects_path):
        timestamps = []
        for root, dirs, files in os.walk(objects_path):
            if "pack" in root or "info" in root:
                continue
            for f in files:
                fpath = os.path.join(root, f)
                try:
                    mtime = os.path.getmtime(fpath)
                    timestamps.append(mtime)
                except OSError:
                    pass

        if timestamps:
            min_ts = datetime.fromtimestamp(min(timestamps))
            max_ts = datetime.fromtimestamp(max(timestamps))
            span = max(timestamps) - min(timestamps)

            results["object_timestamps"] = {
                "earliest": min_ts.isoformat(),
                "latest": max_ts.isoformat(),
                "span_seconds": int(span),
                "total_objects": len(timestamps),
            }

            # Compare object creation dates vs claimed commit date range
            if commits:
                claimed_first = commits[0].author_date.timestamp()
                claimed_last = commits[-1].author_date.timestamp()
                claimed_span = claimed_last - claimed_first

                # Are all objects created AFTER the earliest claimed commit date?
                all_after = all(t > claimed_first + 86400 for t in timestamps)
                # Are all objects created within a narrow window relative to claimed span?
                if claimed_span > 86400 and span < 3600:  # Claims days+ but objects in <1hr
                    results["score"] += 35
                    results["findings"].append(
                        f"🔴 Dosya sistemi: Commit'ler {int(claimed_span/86400)} günlük süreç iddia ediyor "
                        f"ama tüm objeler {int(span)} saniye içinde oluşturulmuş"
                    )
                    results["fs_vs_claimed"] = {
                        "claimed_span_days": round(claimed_span / 86400, 1),
                        "actual_span_seconds": int(span),
                        "mismatch": True,
                    }

                if all_after and claimed_span > 86400 * 7:
                    results["findings"].append(
                        f"🔴 Tüm git objeleri, ilk commit'in iddia ettiği tarihten sonra oluşturulmuş"
                    )
                    results["score"] += 20

    return results


def compute_overall_score(timestamp_r, identity_r, content_r, statistical_r, reflog_r):
    """Compute the final verdict score."""
    total = (
        max(0, timestamp_r["score"]) +
        max(0, identity_r["score"]) +
        max(0, content_r["score"]) +
        max(0, statistical_r["score"]) +
        max(0, reflog_r["score"])
    )

    # Apply trust reductions
    total += min(0, identity_r["score"])  # GPG trust reduction

    if total < 0:
        total = 0

    if total >= 60:
        verdict = "SAHTE"
        verdict_emoji = "🔴"
        verdict_color = "red"
        verdict_desc = "Bu commit geçmişi büyük olasılıkla manipüle edilmiştir."
    elif total >= 30:
        verdict = "ŞÜPHELİ"
        verdict_emoji = "🟡"
        verdict_color = "yellow"
        verdict_desc = "Şüpheli bulgular var, derinlemesine inceleme gerekli."
    else:
        verdict = "MEŞRU"
        verdict_emoji = "🟢"
        verdict_color = "green"
        verdict_desc = "Belirgin manipülasyon kanıtı bulunamadı."

    return {
        "total_score": total,
        "verdict": verdict,
        "verdict_emoji": verdict_emoji,
        "verdict_color": verdict_color,
        "verdict_desc": verdict_desc,
        "breakdown": {
            "timestamp": timestamp_r["score"],
            "identity": identity_r["score"],
            "content": content_r["score"],
            "statistical": statistical_r["score"],
            "reflog": reflog_r["score"],
        }
    }


def full_analysis(repo_path):
    """Run the full 6-layer analysis on a git repository."""
    # Validate repo
    if not os.path.isdir(os.path.join(repo_path, ".git")):
        return {"error": f"'{repo_path}' geçerli bir git reposu değil."}

    commits = parse_commits(repo_path)
    if not commits:
        return {"error": "Repoda commit bulunamadı."}

    # Run all layers
    timestamp_results = analyze_timestamps(commits)
    identity_results = analyze_identity(commits)
    content_results = analyze_content(commits)
    statistical_results = analyze_statistical(commits)
    reflog_results = analyze_reflog(repo_path, commits)

    overall = compute_overall_score(
        timestamp_results, identity_results, content_results,
        statistical_results, reflog_results
    )

    # Combine all findings
    all_findings = (
        timestamp_results["findings"] +
        identity_results["findings"] +
        content_results["findings"] +
        statistical_results["findings"] +
        reflog_results["findings"]
    )

    return _serialize({
        "repo_path": repo_path,
        "total_commits": len(commits),
        "date_range": {
            "first": commits[0].author_date.isoformat(),
            "last": commits[-1].author_date.isoformat(),
        },
        "overall": overall,
        "all_findings": all_findings,
        "commits": [c.to_dict() for c in commits],
        "layers": {
            "timestamp": timestamp_results,
            "identity": identity_results,
            "content": content_results,
            "statistical": statistical_results,
            "reflog": reflog_results,
        }
    })
