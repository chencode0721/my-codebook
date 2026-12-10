---
problems:
  - UVA 11417
---
# GCD 最大公因數

**使用時機** 求兩個非負整數的最大公因數。

利用輾轉相除法：$\gcd(a,b)=\gcd(b,a\bmod b)$。

```cpp
int gcd(int a, int b) {
    while (b != 0) {
        int r = a % b;
        a = b;
        b = r;
    }
    return a;
}
```

**時間複雜度** $O(\log\min(a,b))$（兩數皆正）。

**注意** 任一數為 0 時回傳另一個數；此模板假設輸入非負。
