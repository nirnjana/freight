import React from "react";

export class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, errorMessage: '' };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, errorMessage: error.toString() };
  }

  componentDidCatch(error, errorInfo) {
    console.error("ErrorBoundary caught an error from", this.props.name, error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="glass p-4 text-red-500 w-full h-full flex items-center justify-center font-mono text-xs text-center">
          Error in {this.props.name}<br/>
          {this.state.errorMessage}
        </div>
      );
    }
    return this.props.children; 
  }
}
