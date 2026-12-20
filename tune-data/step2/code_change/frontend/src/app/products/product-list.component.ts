import { CommonModule } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Product } from './product.model';
import { ProductService } from './product.service';

@Component({
  selector: 'app-product-list',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './product-list.component.html'
})
export class ProductListComponent implements OnInit {
  products: Product[] = [];
  selectedId: string | null = null;
  newName = '';
  newPrice: number | null = null;
  error: string | null = null;

  constructor(private productService: ProductService) {}

  ngOnInit(): void {
    this.refresh();
  }

  addProduct(): void {
    if (!this.newName.trim() || !this.newPrice || this.newPrice <= 0) {
      this.error = 'Name is required and price must be positive.';
      return;
    }
    this.productService.add({ name: this.newName.trim(), price: this.newPrice }).subscribe({
      next: () => {
        this.newName = '';
        this.newPrice = null;
        this.refresh();
      },
      error: () => (this.error = 'Could not add the product.')
    });
  }

  removeProduct(): void {
    if (!this.selectedId) {
      return;
    }
    this.productService.remove(this.selectedId).subscribe({
      next: () => {
        this.selectedId = null;
        this.refresh();
      },
      error: () => (this.error = 'Could not remove the product.')
    });
  }

  private refresh(): void {
    this.error = null;
    this.productService.list().subscribe({
      next: products => (this.products = products),
      error: () => (this.error = 'Could not load products.')
    });
  }
}
