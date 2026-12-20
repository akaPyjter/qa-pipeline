package com.example.products;

import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/products")
public class ProductController {

    private final ProductService service;

    public ProductController(ProductService service) {
        this.service = service;
    }

    // Needed so the UI can refresh the list after add/remove.
    @GetMapping
    public List<Product> list() {
        return service.findAll();
    }

    // 201 Created, 400 on invalid body (handled by ApiExceptionHandler)
    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public Product add(@Valid @RequestBody CreateProductRequest request) {
        return service.add(request);
    }

    // 204 No Content, 404 when the product does not exist
    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void remove(@PathVariable String id) {
        service.remove(id);
    }
}
