# 埃氏篩 Eratosthenes

**使用時機** 一次求出 0 到 n 的所有質數，避免每次重新判斷。

```cpp
vector<bool> sieve(int n) {
    vector<bool> prime(n + 1, true);
    prime[0] = false;
    if (n >= 1) prime[1] = false;
    for (int i = 2; i <= n / i; i++) {
        if (!prime[i]) continue;
        for (long long j = 1LL*i*i;
             j <= n; j += i)
            prime[j] = false;
    }
    return prime;
}
```

**複雜度** 時間 $O(n\log\log n)$，空間 $O(n)$。

**注意** n 必須非負且記憶體足夠。0 和 1 都不是質數；從平方開始標記。
