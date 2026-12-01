package example.orders.legacy;

public class DbConfig {
    // BENCHMARK_CASE: TN004
    private static final String PASSWORD = System.getenv("DB_PASSWORD");

    public static String password() {
        return PASSWORD;
    }
}
