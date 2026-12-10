---
problems:
  - UVA 10242
---
# 平行四邊形第四點

**使用時機** 已知共同端點 O，以及與 O 相鄰的 A、B，求第四個頂點 C。

$$ C=A+B-O $$

```cpp
struct Point {
    double x, y;
};
Point fourth(Point a, Point b, Point o) {
    return {a.x + b.x - o.x,
            a.y + b.y - o.y};
}
```

**時間複雜度** $O(1)$。

**注意** 先辨識重複端點。UVA 10242 的座標用 double，依題目要求輸出三位小數。
