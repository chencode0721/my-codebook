# 埃拉托斯特尼篩法

找出 1～M 之間的所有質數。時間複雜度：$O(M\log\log M)$。

```cpp
int M = 1000000;

vector<bool> p(M + 1, true);
p[0] = false;
p[1] = false;

for (int i = 2; i * i <= M; i++)
{
    if (p[i] == true)
    {
        for (int j = i * i; j <= M; j += i)
        {
            p[j] = false;
        }
    }
}
```

`p[i] == true` 代表 i 是質數（0 ≤ i ≤ M）。
