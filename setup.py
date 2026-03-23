from setuptools import setup, find_packages

setup(
    name="smtp_separator",
    version="0.0.1",
    description="Separate SMTP credentials from IMAP credentials on Email Account",
    author="ACPL Group",
    author_email="info@acplgroupindia.co.in",
    packages=find_packages(),
    zip_safe=False,
    include_package_data=True,
    install_requires=[],
)
