# CryptoCore Performance Report

## 1. Test environment

- Project: CryptoCore 1.2.0, Sprint 8 development.
- Date: 2026-11-30.
- Platform: Windows 11 (win32).
- Python: 3.11.9.
- PyCryptodome: 3.23.0.
- pytest: 9.1.1.
- CPU and RAM: not recorded.

## 2. Reproducing the benchmarks

Run from the project root in the activated virtual environment:

```powershell
python -m pytest tests/integration/test_crypto_performance.py -v -s
python -m pytest tests/integration/test_pbkdf2_performance.py -v -s
```

The million-iteration PBKDF2 test is marked `slow`. It is included in the commands above but excluded by the `--fast` option of `tests/run_tests.py`.

## 3. Methodology

The AES and hash benchmarks process the same deterministic 262,144-byte (256 KiB) input. AES uses a randomly generated 128-bit key, with a 16-byte IV for CBC, CFB, OFB and CTR and a 12-byte nonce for GCM. GCM also authenticates the AAD `CryptoCore benchmark` and produces a 16-byte tag.

Elapsed wall-clock time is measured using `time.perf_counter()`. Throughput is calculated as `input_size_bytes / (1024 ** 2) / elapsed_seconds` and reported in MiB/s. Key and IV/nonce generation take place outside the timed operations. Each operation is measured once. ECB and CBC include PKCS#7 padding processing; throughput is normalized to the original plaintext size. GCM measurements include authentication. AES benchmarks verify that recovered plaintext equals the original input. Hash benchmarks compare the computed digest against Python's `hashlib` implementation outside the timed operation.

## 4. AES results

| Mode | Encryption (s) | Encryption (MiB/s) | Decryption (s) | Decryption (MiB/s) | Status |
|---|---:|---:|---:|---:|---|
| AES-128-ECB | 0.077101 | 3.242 | 0.055524 | 4.503 | PASS |
| AES-128-CBC | 0.122533 | 2.040 | 0.119303 | 2.095 | PASS |
| AES-128-CFB | 0.232324 | 1.076 | 0.134296 | 1.862 | PASS |
| AES-128-OFB | 0.119561 | 2.091 | 0.142945 | 1.749 | PASS |
| AES-128-CTR | 0.139812 | 1.788 | 0.144192 | 1.734 | PASS |
| AES-128-GCM | 0.383689 | 0.652 | 0.415097 | 0.602 | PASS |

GCM was remeasured after adding GHASH cache cleanup; the GCM row contains the updated single-run result. ECB had the highest measured throughput. It is not recommended for protecting ordinary confidential data because it reveals repeated plaintext patterns and does not provide authentication. GCM had the lowest measured AES throughput in this run; its custom GHASH and authentication operations introduce additional work. These single-run measurements do not isolate the cost of each internal operation.

## 5. Hash results

| Algorithm | Hashing time (s) | Throughput (MiB/s) | Status |
|---|---:|---:|---|
| SHA-256 | 1.400425 | 0.179 | PASS |
| SHA3-256 | 2.756627 | 0.091 | PASS |

Both custom hash implementations produced the same digest as the corresponding `hashlib` function. SHA-256 was faster on this input in the tested environment. Native implementations are expected to be substantially faster than the educational Python implementations, but their performance was not measured in these tests.

AES and hash benchmark result: `8 passed in 6.44s`.

## 6. PBKDF2-HMAC-SHA256 results

The benchmark uses password `performance-test`, salt `cryptocore-salt`, and a 32-byte derived key. These fixed inputs are for testing only; production salts must be unique and randomly generated.

| Iterations | Elapsed time (s) | Status |
|---:|---:|---|
| 10,000 | 7.279 | PASS |
| 100,000 | 70.023 | PASS |
| 1,000,000 | 706.108 | PASS |

PBKDF2 benchmark result: `3 passed in 783.49s (0:13:03)`.

The observed runtime grows approximately linearly with the iteration count at a fixed derived-key length. The million-iteration calculation completed in approximately 11 minutes 46 seconds. The performance test checks the derived-key length; separate known-answer and OpenSSL interoperability tests establish correctness at their tested iteration counts. This benchmark alone does not establish correctness for every input or a satisfactory performance threshold.

## 7. Limitations and security considerations

- Results are wall-clock measurements from one machine and one run per algorithm, not statistically robust estimates.
- No CPU/RAM characterization, warm-up protocol, repeated samples, or confidence intervals were recorded.
- No minimum throughput or maximum acceptable execution time is asserted by these tests.
- The AES/hash throughput measurements use 256 KiB of input; they do not prove large-file performance or constant-memory usage.
- CryptoCore uses PyCryptodome for the AES block primitive, while mode logic and custom hash/HMAC/PBKDF2 processing incur Python overhead.
- The ability to complete one million PBKDF2 iterations is demonstrated, but the measured runtime is a significant practical limitation. Do not claim that the custom implementation meets an unspecified efficiency threshold.
- Algorithm selection must prioritize the required security properties rather than throughput alone.
- CryptoCore is an educational project; production applications should use established, reviewed cryptographic implementations.

## 8. Conclusion

All eleven benchmark test cases passed in their respective runs. The tests record AES encryption and decryption throughput for six modes, SHA-256 and SHA3-256 hashing throughput, and PBKDF2 runtime at three iteration counts. This documents the Sprint 8 TEST-5 benchmark measurements. A final combined test run and security review are separate verification tasks.
