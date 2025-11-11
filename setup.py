# Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online

from __future__ import annotations

from pathlib import Path

from setuptools import find_packages, setup

README = Path(__file__).with_name("README.md").read_text(encoding="utf-8")

setup(
    name="memvid_tool",
    version="0.1.0",
    description="Convert textual knowledge bases into QR-encoded videos with semantic retrieval.",
    long_description=README,
    long_description_content_type="text/markdown",
    author="OpenAI Codex",
    license="MIT",
    packages=find_packages(exclude=("tests", "examples")),
    python_requires=">=3.9",
    install_requires=[
        "numpy>=1.24",
        "Pillow>=10.0",
        "qrcode>=7.4",
        "moviepy>=1.0",
        "sentence-transformers>=2.2",
        "PyPDF2>=3.0",
        "faiss-cpu>=1.7",
        "scikit-learn>=1.3",
        "pyzbar>=0.1.9",
        "openai>=1.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0",
        ],
    },
    include_package_data=True,
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    project_urls={
        "Source": "https://github.com/openai/memvid_tool",
        "Documentation": "https://github.com/openai/memvid_tool/blob/main/README.md",
    },
)
