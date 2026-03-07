from setuptools import setup, find_packages

setup(
    name='kelly-betting',
    version='0.1.0',
    description='Kelly Criterion Sports Betting Analyzer for MLB and NBA',
    author='Carlos',
    python_requires='>=3.10',
    package_dir={'': 'src'},
    packages=find_packages(where='src'),
    install_requires=[
        'pydantic>=2.0.0',
        'pydantic-settings>=2.0.0',
        'click>=8.0.0',
        'rich>=13.0.0',
        'aiohttp>=3.8.0',
        'psycopg2-binary>=2.9.0',
    ],
    extras_require={
        'dev': [
            'pytest>=7.0.0',
            'pytest-asyncio>=0.21.0',
        ],
        'ml': [
            'numpy>=1.24.0',
            'pandas>=2.0.0',
            'scikit-learn>=1.3.0',
            'scipy>=1.11.0',
        ],
    },
    entry_points={
        'console_scripts': [
            'kelly-betting=betting.cli.commands:cli',
        ],
    },
    classifiers=[
        'Development Status :: 3 - Alpha',
        'Intended Audience :: Developers',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
    ],
)
