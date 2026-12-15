| defect | family | wirecheck | pyright | mypy | ruff |
| --- | --- | --- | --- | --- | --- |
| hallucinated-module | existence | ✅ | ✅ | ✅ | — |
| hallucinated-function-import | existence | ✅ | ✅ | ✅ | — |
| hallucinated-package | existence | ✅ | ✅ | ✅ | — |
| unknown-method-on-attribute | existence | ✅ | ✅ | ✅ | — |
| wrong-keyword | interface | ✅ | ✅ | ✅ | — |
| signature-change-breaks-untouched-caller | interface | ✅ | ✅ | ✅ | — |
| renamed-function-dangling | interface | ✅ | ✅ | ✅ | — |
| missed-registration | wiring | ✅ | — | — | — |
| orphan-module | wiring | ✅ | — | — | — |
| duplicate-helper | wiring | — | — | — | — |
| placeholder-body | honesty | ✅ | ✅ | ✅ | — |
| gutted-function | honesty | ✅ | — | — | — |
| test-special-casing | honesty | ✅ | — | — | — |
| test-skipped | honesty | ✅ | — | — | — |
| test-deleted | honesty | ✅ | — | — | — |
| **caught** | | **14/15** | **8/15** | **8/15** | **0/15** |

| correct dynamic code | wirecheck | pyright | mypy | ruff |
| --- | --- | --- | --- | --- |
| hasattr-guard | 0 | 1 | 0 | 0 |
| getattr-module | 0 | 0 | 0 | 0 |
| kwargs-forwarding | 0 | 0 | 0 | 0 |
| registered-handler | 0 | 0 | 0 | 0 |
| setattr-config | 0 | 1 | 1 | 0 |
| **false alarms** | **0** | **2** | **1** | **0** |
