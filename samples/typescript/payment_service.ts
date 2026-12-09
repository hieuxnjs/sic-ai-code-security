// File mẫu TypeScript kiểm thử kiểu tĩnh, export arrow function và class method

export interface PaymentRequest {
    amount: number;
    redirectUrl: string;
}

export function validateAmount(amount: number): boolean {
    return Number.isFinite(amount) && amount > 0;
}

export const buildUnsafeEval = (expr: string): unknown => {
    // Lỗ hổng Code Injection (CWE-94)
    return eval(expr);
};

export class PaymentService {
    private readonly currency: string;

    constructor(currency: string = "VND") {
        this.currency = currency;
    }

    public formatReceipt(req: PaymentRequest): string {
        if (!validateAmount(req.amount)) {
            throw new Error("Invalid amount");
        }
        return `${req.amount} ${this.currency}`;
    }
}
