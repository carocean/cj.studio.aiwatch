"""Offline BP8 conversation handoff into the existing departure replay."""

import argparse
from dataclasses import asdict
import json

from air_conditioner_replay import Observation, Replay, Rule


def scenario(request_reminder=False, confirm_reminder=False, withdraw_reminder=False):
    """Script BP8's explicit choice; never infer a reminder from a command."""
    rule = Rule("demo-ac", "离开空调感应范围了，记得关空调。")
    replay = Replay(rule)
    transitions = [
        {"action": "deferred_shutoff_not_available", "appliance": rule.appliance,
         "reason": "local_only_outside_sensing_range"},
    ]
    if confirm_reminder and not request_reminder:
        raise ValueError("confirmation requires an explicit reminder request")
    if withdraw_reminder and not request_reminder:
        raise ValueError("withdrawal requires an explicit reminder request")
    if withdraw_reminder and confirm_reminder:
        raise ValueError("cannot confirm a withdrawn reminder")
    if request_reminder:
        transitions.append({
            "action": "propose_reminder_rule",
            "rule": {**asdict(rule), "trigger": "confirmed_departure",
                     "frequency": "once_per_departure"},
        })
    if withdraw_reminder:
        transitions.append({"action": "withdraw_reminder_proposal", "appliance": rule.appliance})
    if confirm_reminder:
        replay.confirm(-1)
        transitions.append({"action": "confirm_reminder_rule", "appliance": rule.appliance})

    # Loss of the local transport is unknown, not evidence of departure.
    samples = [
        Observation(rule.appliance, 0, 0, "inside"),
        Observation(rule.appliance, 1, 1, "unknown"),
        Observation(rule.appliance, 5, 5, "unknown"),
        Observation(rule.appliance, 6, 6, "outside"),
        Observation(rule.appliance, 10, 10, "outside"),
        Observation(rule.appliance, 11, 11, "inside"),
        Observation(rule.appliance, 12, 12, "outside"),
        Observation(rule.appliance, 16, 16, "outside"),
        Observation(rule.appliance, 16, 16, "outside"),
        Observation(rule.appliance, 17, 17, "outside"),
    ]
    observations = [
        {"observation": asdict(sample), "request": replay.observe(sample)}
        for sample in samples
    ]
    return {"transitions": transitions, "replay": observations, "appliance_commands": []}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request-reminder", action="store_true")
    parser.add_argument("--confirm-reminder", action="store_true")
    parser.add_argument("--withdraw-reminder", action="store_true")
    arguments = parser.parse_args()
    if arguments.confirm_reminder and not arguments.request_reminder:
        parser.error("--confirm-reminder requires --request-reminder")
    if arguments.withdraw_reminder and not arguments.request_reminder:
        parser.error("--withdraw-reminder requires --request-reminder")
    if arguments.withdraw_reminder and arguments.confirm_reminder:
        parser.error("cannot confirm a withdrawn reminder")
    print(json.dumps(
        scenario(arguments.request_reminder, arguments.confirm_reminder,
                 arguments.withdraw_reminder),
        ensure_ascii=False, indent=2,
    ))


if __name__ == "__main__":
    main()
