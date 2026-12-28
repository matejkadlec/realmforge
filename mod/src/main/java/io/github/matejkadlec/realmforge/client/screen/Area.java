package io.github.matejkadlec.realmforge.client.screen;

/** A rectangle of a window, in the window's own pixels: something drawn there, or what takes a click. */
public record Area(int x, int y, int width, int height) {
    public int right() {
        return x + width;
    }

    public int bottom() {
        return y + height;
    }

    public int centerX() {
        return x + width / 2;
    }

    public boolean contains(double atX, double atY) {
        return atX >= x && atX < right() && atY >= y && atY < bottom();
    }
}
