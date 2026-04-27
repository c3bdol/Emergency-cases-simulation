# -*- coding: utf-8 -*-
from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from typing import List


def to_ampm(total_seconds: int) -> str:
    hours = (total_seconds // 3600) % 24
    mins = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    period = "PM" if hours >= 12 else "AM"
    hours = hours % 12 or 12
    return f"{hours:02d}:{mins:02d}:{secs:02d} {period}"


def format_duration(total_seconds: int) -> str:
    minutes, seconds = divmod(total_seconds, 60)
    return f"{minutes}m {seconds}s"


@dataclass
class Location:
    x: int
    y: int

    def distance_to(self, other: "Location") -> int:
        return abs(self.x - other.x) + abs(self.y - other.y)


@dataclass
class EmergencyCase(Location):
    case_id: int
    arrival: int
    severity: str
    service_time: int
    assigned_ambulance: int | None = None
    time_to_reach_patient: int = 0
    distance_to_hospital: int = 0
    hospital_arrival_time: int = 0
    dispatch_start_time: int = 0
    dispatch_end_time: int = 0
    ambulance_waiting_time: int = 0
    doctor_id: int | None = None
    treatment_start_time: int = 0
    treatment_end_time: int = 0
    hospital_waiting_time: int = 0
    success: bool = False

    @staticmethod
    def severity_value(severity: str) -> int:
        return {"Critical": 3, "Medium": 2, "Low": 1}[severity]

    @property
    def total_time(self) -> int:
        return self.treatment_end_time - self.arrival


@dataclass
class Ambulance(Location):
    ambulance_id: int
    available_time: int = 0


@dataclass
class Doctor:
    doctor_id: int
    available_time: int = 0
    success_rate: float = 0.0


@dataclass
class SimulationConfig:
    num_ambulances: int = 3
    num_doctors: int = 3
    grid_limit: int = 50
    arrival_gap_min_seconds: int = 0
    arrival_gap_max_seconds: int = 10
    service_time_min: int = 3
    service_time_max: int = 8
    traffic_delay_min: int = 1
    traffic_delay_max: int = 3
    doctor_success_min: float = 0.70
    doctor_success_max: float = 0.95
    severity_levels: List[str] = field(default_factory=lambda: ["Low", "Medium", "Critical"])
    severity_factors: dict[str, float] = field(
        default_factory=lambda: {"Low": 1.0, "Medium": 0.75, "Critical": 0.5}
    )


class EmergencySimulation:
    def __init__(self, config: SimulationConfig) -> None:
        self.config = config
        self.hospital = Location(
            x=random.randint(0, config.grid_limit),
            y=random.randint(0, config.grid_limit),
        )
        self.cases: List[EmergencyCase] = []
        self.ambulances: List[Ambulance] = []
        self.doctors: List[Doctor] = []

    def run(self) -> None:
        print("\n" + "=" * 90)
        print("  LIVE SIMULATION RUN")
        print("=" * 90)
        print(f"Hospital location: ({self.hospital.x}, {self.hospital.y})")
        print(
            "Live mode: a new emergency case will arrive every "
            f"{self.config.arrival_gap_min_seconds}-{self.config.arrival_gap_max_seconds} seconds"
        )
        print("Press Ctrl+C to stop the simulation and show the final reports.")

        current_time = 0
        self.cases = []
        self.ambulances = [
            Ambulance(
                ambulance_id=index,
                x=random.randint(0, self.config.grid_limit),
                y=random.randint(0, self.config.grid_limit),
            )
            for index in range(1, self.config.num_ambulances + 1)
        ]
        print("\nStep 1: Ambulances created")
        for ambulance in self.ambulances:
            print(
                f"  Ambulance {ambulance.ambulance_id} at "
                f"({ambulance.x}, {ambulance.y})"
            )

        self.doctors = [
            Doctor(
                doctor_id=index,
                success_rate=round(
                    random.uniform(
                        self.config.doctor_success_min, self.config.doctor_success_max
                    ),
                    2,
                ),
            )
            for index in range(1, self.config.num_doctors + 1)
        ]
        print("\nStep 2: Doctors created")
        for doctor in self.doctors:
            print(
                f"  Doctor {doctor.doctor_id} with success rate "
                f"{doctor.success_rate * 100:.0f}%"
            )

        case_number = 1
        print("\nStep 3: Live emergency stream started")

        try:
            while True:
                gap_seconds = random.randint(
                    self.config.arrival_gap_min_seconds,
                    self.config.arrival_gap_max_seconds,
                )
                if case_number > 1:
                    print(f"\nWaiting {gap_seconds} seconds for the next emergency case...")
                    time.sleep(gap_seconds)

                current_time += gap_seconds

                case = EmergencyCase(
                    case_id=case_number,
                    x=random.randint(0, self.config.grid_limit),
                    y=random.randint(0, self.config.grid_limit),
                    arrival=current_time,
                    severity=random.choice(self.config.severity_levels),
                    service_time=random.randint(
                        self.config.service_time_min, self.config.service_time_max
                    ),
                )
                self.cases.append(case)
                print(
                    f"\nNew emergency case {case.case_id} received at {to_ampm(case.arrival)} "
                    f"| severity: {case.severity} "
                    f"| location: ({case.x}, {case.y}) "
                    f"| service time: {case.service_time}"
                )

                available_ambulances = [
                    ambulance
                    for ambulance in self.ambulances
                    if ambulance.available_time <= case.arrival
                ]

                if available_ambulances:
                    selected_ambulance = min(
                        available_ambulances,
                        key=lambda ambulance: ambulance.distance_to(case),
                    )
                    start_time = case.arrival
                else:
                    selected_ambulance = min(
                        self.ambulances,
                        key=lambda ambulance: ambulance.distance_to(case),
                    )
                    start_time = selected_ambulance.available_time

                reach_time = selected_ambulance.distance_to(case)
                distance_to_hospital = case.distance_to(self.hospital)
                traffic_delay = random.randint(
                    self.config.traffic_delay_min, self.config.traffic_delay_max
                )

                case.assigned_ambulance = selected_ambulance.ambulance_id
                case.time_to_reach_patient = reach_time
                case.distance_to_hospital = distance_to_hospital
                case.dispatch_start_time = start_time
                case.dispatch_end_time = start_time + case.service_time
                case.ambulance_waiting_time = start_time - case.arrival
                case.hospital_arrival_time = (
                    start_time + reach_time + distance_to_hospital + traffic_delay
                )

                selected_ambulance.available_time = case.dispatch_end_time
                print(
                    f"  Case {case.case_id}: Ambulance {selected_ambulance.ambulance_id} assigned "
                    f"| dispatch start: {to_ampm(start_time)} "
                    f"| patient reach: {reach_time} "
                    f"| wait: {format_duration(case.ambulance_waiting_time)} "
                    f"| hospital arrival: {to_ampm(case.hospital_arrival_time)}"
                )

                available_doctors = [
                    doctor
                    for doctor in self.doctors
                    if doctor.available_time <= case.hospital_arrival_time
                ]

                if available_doctors:
                    selected_doctor = random.choice(available_doctors)
                    start_time = case.hospital_arrival_time
                else:
                    selected_doctor = min(self.doctors, key=lambda doctor: doctor.available_time)
                    start_time = selected_doctor.available_time

                case.doctor_id = selected_doctor.doctor_id
                case.treatment_start_time = start_time
                case.treatment_end_time = start_time + case.service_time
                case.hospital_waiting_time = start_time - case.hospital_arrival_time

                success_factor = self.config.severity_factors[case.severity]
                case.success = random.random() < (selected_doctor.success_rate * success_factor)

                selected_doctor.available_time = case.treatment_end_time
                outcome = "Success" if case.success else "Failed"
                print(
                    f"  Case {case.case_id}: Doctor {selected_doctor.doctor_id} assigned "
                    f"| treatment start: {to_ampm(case.treatment_start_time)} "
                    f"| wait: {format_duration(case.hospital_waiting_time)} "
                    f"| treatment end: {to_ampm(case.treatment_end_time)} "
                    f"| outcome: {outcome}"
                )
                case_number += 1
        except KeyboardInterrupt:
            print("\n\nSimulation stopped by user.")

        self.cases.sort(key=lambda current_case: current_case.case_id)
        print(f"\nLive stream ended. Total cases handled: {len(self.cases)}")

        print("\nStep 4: Final reports")
        self._print_ambulance_report()
        self._print_hospital_report()
        self._print_summary_report()

    def _print_ambulance_report(self) -> None:
        print("\n" + "=" * 90)
        print("  PHASE 1 - AMBULANCE DISPATCH")
        print(f"  Hospital location: ({self.hospital.x}, {self.hospital.y})")
        print(
            "  Case arrivals are generated randomly every "
            f"{self.config.arrival_gap_min_seconds}-{self.config.arrival_gap_max_seconds} seconds"
        )
        print("=" * 90)
        print(
            f"\n{'Case':<5}{'Called':<15}{'Severity':<10}{'Amb':<5}"
            f"{'ReachPt':<15}{'DistHosp':<10}{'ArrHosp':<15}{'Wait':<5}"
        )
        print("-" * 90)

        for case in self.cases:
            print(
                f"{case.case_id:<5}"
                f"{to_ampm(case.arrival):<15}"
                f"{case.severity:<10}"
                f"{case.assigned_ambulance:<5}"
                f"{case.time_to_reach_patient:<15}"
                f"{case.distance_to_hospital:<10}"
                f"{to_ampm(case.hospital_arrival_time):<15}"
                f"{format_duration(case.ambulance_waiting_time):<5}"
            )

        average_wait = sum(case.ambulance_waiting_time for case in self.cases) / len(self.cases)
        print(f"\nAverage Ambulance Wait: {format_duration(round(average_wait))}")

    def _print_hospital_report(self) -> None:
        hospital_queue = sorted(self.cases, key=lambda case: case.hospital_arrival_time)

        print("\n" + "=" * 90)
        print("  PHASE 2 - HOSPITAL TREATMENT (ordered by hospital arrival)")
        print("=" * 90)
        print(
            f"\n{'ID':<4}{'ArrHosp':<15}{'Severity':<10}{'Doc':<5}"
            f"{'TreatStart':<14}{'TreatEnd':<14}{'Wait':<6}{'Outcome':<10}"
        )
        print("-" * 90)

        for case in hospital_queue:
            outcome = "Success" if case.success else "Failed"
            print(
                f"{case.case_id:<4}"
                f"{to_ampm(case.hospital_arrival_time):<15}"
                f"{case.severity:<10}"
                f"{case.doctor_id:<5}"
                f"{to_ampm(case.treatment_start_time):<14}"
                f"{to_ampm(case.treatment_end_time):<14}"
                f"{format_duration(case.hospital_waiting_time):<6}"
                f"{outcome:<10}"
            )

        average_wait = sum(case.hospital_waiting_time for case in hospital_queue) / len(hospital_queue)
        success_rate = sum(1 for case in hospital_queue if case.success) / len(hospital_queue)
        critical_cases = [case for case in hospital_queue if case.severity == "Critical"]
        critical_success_rate = (
            sum(1 for case in critical_cases if case.success) / len(critical_cases)
            if critical_cases
            else 0
        )

        print(f"\nAverage Hospital Wait : {format_duration(round(average_wait))}")
        print(f"Overall Success Rate  : {success_rate * 100:.2f} %")
        print(f"Critical Success Rate : {critical_success_rate * 100:.2f} %")

    def _print_summary_report(self) -> None:
        print("\n" + "=" * 90)
        print("  END-TO-END SUMMARY")
        print("=" * 90)
        print(
            f"\n{'ID':<4}{'Called':<15}{'ArrHosp':<15}{'TreatEnd':<14}"
            f"{'TotalTime':<12}{'Severity':<10}{'Outcome'}"
        )
        print("-" * 90)

        for case in sorted(self.cases, key=lambda current_case: current_case.case_id):
            outcome = "Success" if case.success else "Failed"
            print(
                f"{case.case_id:<4}"
                f"{to_ampm(case.arrival):<15}"
                f"{to_ampm(case.hospital_arrival_time):<15}"
                f"{to_ampm(case.treatment_end_time):<14}"
                f"{format_duration(case.total_time):<12}"
                f"{case.severity:<10}"
                f"{outcome}"
            )

        overall_average = sum(case.total_time for case in self.cases) / len(self.cases)
        print(
            "\nAverage Total Time (call -> treatment end): "
            f"{format_duration(round(overall_average))}"
        )


def read_positive_int(prompt: str, default: int) -> int:
    raw_value = input(f"{prompt} [{default}]: ").strip()

    if not raw_value:
        return default

    try:
        value = int(raw_value)
    except ValueError:
        print(f"Invalid input. Using default value: {default}")
        return default

    if value <= 0:
        print(f"Value must be greater than 0. Using default value: {default}")
        return default

    return value


def main() -> None:
    print("Emergency Simulation Setup")
    num_ambulances = read_positive_int(
        "Enter number of ambulances", SimulationConfig.num_ambulances
    )
    num_doctors = read_positive_int("Enter number of doctors", SimulationConfig.num_doctors)

    config = SimulationConfig(
        num_ambulances=num_ambulances,
        num_doctors=num_doctors,
    )
    simulation = EmergencySimulation(config)
    simulation.run()


if __name__ == "__main__":
    main()
