
# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py
"""

import csv
import re
import sys
from collections import Counter

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []

    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)

    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            숫자문자열 = 원값.strip()

            if not re.fullmatch(
                r"[+-]?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)",
                숫자문자열
            ):
                raise ValueError

            값 = int(숫자문자열.replace(",", ""))

        except ValueError:
            print("숫자로 변환되지 않은 값:", repr(원값))
            버림["숫자가 아님"] += 1
            continue

        if 값 == 설정["최댓값"]:
            print("경계값 확인:", 분류, 값)

        if 값 < 0 or 값 > 설정["최댓값"]:
            print("범위 밖 발견:", 분류, 값)
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


# 14주차 리팩터링 ①
# 합계, 건수, 최댓값을 한 번에 계산한다.
def 묶기(남김):
    """분류별로 [합계, 건수, 최댓값]을 한 번에 구한다."""
    결과 = {}

    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]

        결과[분류][0] = 결과[분류][0] + 값
        결과[분류][1] = 결과[분류][1] + 1

        if 값 > 결과[분류][2]:
            결과[분류][2] = 값

    return 결과


# 14주차 리팩터링 ②
# 반복되는 출력 부분을 함수로 분리한다.
def 표_찍기(제목, 표, 단위):
    """분류별 숫자 하나를 큰 값부터 줄 세워 찍는다."""
    print()
    print(제목)

    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (
            분류,
            format(표[분류], ","),
            단위
        ))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]

    # 묶기() 함수로 집계
    결과 = 묶기(남김)

    합계 = {}
    건수 = {}
    최대 = {}

    for 분류 in 결과:
        합계[분류] = 결과[분류][0]
        건수[분류] = 결과[분류][1]
        최대[분류] = 결과[분류][2]

    # 표_찍기() 함수로 출력
    표_찍기("[분류별 합계]", 합계, 단위)
    표_찍기("[분류별 건수]", 건수, "건")
    표_찍기("[분류별 최댓값]", 최대, 단위)

    # 전체 평균 계산
    print()
    if len(남김) > 0:
        전체합 = 0

        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값

        print("전체 평균: %.1f %s" % (
            전체합 / len(남김),
            단위
        ))
    else:
        print("전체 평균: 분석할 행이 없습니다")

def 내보내기(합계, 경로="결과.csv"):
    """분류별 합계를 새 CSV 파일로 저장한다."""
    with open(경로, "w", encoding="utf-8-sig", newline="") as f:
        쓰기 = csv.writer(f)
        쓰기.writerow(["분류", "합계"])

        for 분류, 값 in sorted(합계.items(), key=lambda x: -x[1]):
            쓰기.writerow([분류, 값])

def main():
    # sys.argv는 명령에 적은 단어들의 목록입니다.
    if len(sys.argv) >= 2:
        이름 = sys.argv[1]  # 두 번째 단어
    else:
        이름 = config.사용할_도메인

    설정 = config.DOMAINS[이름]
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    # ③ 분류 개수 및 분류 이름 확인
    print("\n[분류 목록 확인]")

    분류목록 = sorted(
        set(행[설정["분류열"]] for 행 in 행들)
    )

    for 분류 in 분류목록:
        print(repr(분류))

    print("분류 개수:", len(분류목록))

    # ④ 중복 데이터 확인
    중복검사 = Counter(
        tuple(행.items()) for 행 in 행들
    )

    print("\n[중복 데이터 확인]")

    for 행, 개수 in 중복검사.items():
        if 개수 > 1:
            print(dict(행), "등장 횟수:", 개수)

    중복행수 = sum(
        개수 - 1
        for 개수 in 중복검사.values()
        if 개수 > 1
    )

    print("중복 추가 행 수:", 중복행수)

    # 데이터 정제
    남김, 버림 = 정제(행들, 설정)

    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join(
            "%s %d" % (k, v)
            for k, v in 버림.items()
        )
    ))

    분석하고_출력하기(남김, 설정)

    결과 = 묶기(남김)

    합계 = {}
    for 분류 in 결과:
        합계[분류] = 결과[분류][0]

    내보내기(합계)

if __name__ == "__main__":
    main()
