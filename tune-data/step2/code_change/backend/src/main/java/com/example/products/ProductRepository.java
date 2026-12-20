package com.example.products;

import org.springframework.stereotype.Repository;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

/** Sample in-memory storage. Replace with a JPA repository in the real implementation. */
@Repository
public class ProductRepository {

    private final Map<String, Product> store = new ConcurrentHashMap<>();

    public Product save(Product product) {
        store.put(product.id(), product);
        return product;
    }

    public Optional<Product> findById(String id) {
        return Optional.ofNullable(store.get(id));
    }

    public List<Product> findAll() {
        return new ArrayList<>(store.values());
    }

    public boolean deleteById(String id) {
        return store.remove(id) != null;
    }
}
