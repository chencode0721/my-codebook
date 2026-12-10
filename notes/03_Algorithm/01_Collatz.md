---
problems:
  - UVA 100
---
# Collatz 3n + 1

**觀念** 依奇偶執行不同運算，直到數值等於 1。長度要包含起點和終點。

```cpp
int cycleLength(long long n) {
    int len = 1;
    while (n != 1) {
        if (n % 2 == 0) n /= 2;
        else n = 3 * n + 1;
        len++;
    }
    return len;
}
```

**注意** 正整數輸入且中間值須在型別範圍內。走訪區間前可用 min、max 決定上下界，但輸出仍保留原輸入順序。
